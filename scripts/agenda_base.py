"""Base da agenda de vencimentos e eventos das debêntures (pagamentos de juros, amortizações,
vencimentos) projetada a partir da planilha "Características" do SND.

Uso: python3 -I agenda_base.py <snd.xls> <data.json do Raio-X> <names.py> <saida.json> [premios.json]

Regras:
- Só séries em circulação (Quantidade em Mercado > 0) com vencimento a partir de hoje.
- Datas nominais (o pagamento cai no dia útil seguinte quando a data não é útil).
- Juros: a cada N meses a partir da carência (= 1º pagamento) até o vencimento.
- Amortização: a cada N meses a partir da carência até o vencimento; sem periodicidade = bullet.
  Percentual fixo usa a taxa do SND; percentual variável (cronograma só na escritura) é estimado
  em parcelas iguais do saldo remanescente e marcado como estimado.
- Valores em R$ (saldo de hoje = Quantidade em Mercado x Valor Nominal Atual), sem juros.
"""
import sys, os, re, json, unicodedata, datetime as dt, calendar

snd, datajson, namespy, out = sys.argv[1:5]
premf = sys.argv[5] if len(sys.argv) > 5 else None
HOJE = dt.date.today()

src = open(namespy, encoding='utf-8').read()
src = src.split('\nnames={}')[0].replace("d=json.load(open(S+'data.json'))", "d={'c':[]}")
ns = {}; exec(compile(src, 'names.py', 'exec'), ns)
cvm = json.load(open(datajson))['c']
NJ = os.path.join(os.path.dirname(datajson), 'names.json')
names = json.load(open(NJ)) if os.path.exists(NJ) else {}
def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().upper()
    s = re.sub(r'[^A-Z0-9 ]', ' ', s)
    s = re.sub(r'\b(S ?A|SA|LTDA|CIA|COMPANHIA|EM RECUPERACAO JUDICIAL)\b', ' ', s)
    return ' '.join(s.split())
cvm_by, cvm_cnpj = {}, {}
for x in cvm: cvm_by.setdefault(norm(x[1]), x[0]); cvm_cnpj[re.sub(r'\D', '', x[2] or '')] = x[0]
def nome(rs, cnpj):
    cd = cvm_cnpj.get(re.sub(r'\D', '', cnpj or '').zfill(14)) or cvm_by.get(norm(rs))
    if cd and (names.get(cd) or [None])[0]: return names[cd][0], names[cd][1]
    if cd and ns['OV'].get(cd): return ns['OV'][cd], None
    return ns['clean'](rs.strip()), None

def fnum(v):
    v = (v or '').strip()
    if v in ('', '-'): return None
    v = v.replace(',', '.') if v.count(',') == 1 and '.' not in v else v.replace('.', '').replace(',', '.') if ',' in v else v
    try: return float(v)
    except ValueError: return None
def iq(v):
    try: return int(v)
    except (TypeError, ValueError): return 0
def pd(s):
    try: d, m, a = map(int, s.split('/')); return dt.date(a, m, d)
    except Exception: return None
def addm(d, n, dia):
    m = d.month - 1 + n; a = d.year + m // 12; m = m % 12 + 1
    return dt.date(a, m, min(dia, calendar.monthrange(a, m)[1]))
def datas(car, cada, un, venc):
    """Datas de pagamento de car até venc (inclusive), passo cada meses/dias."""
    if not car: return [venc]
    if car > venc: return [venc]
    if not cada: return sorted({car, venc})
    r, d, k = [], car, 0
    while d < venc and k < 2000:
        r.append(d); k += 1
        d = addm(car, cada * k, car.day) if un != 'DIA' else car + dt.timedelta(days=cada * k)
    r.append(venc)
    return r

L = open(snd, encoding='latin1').read().splitlines()
i = [k for k, l in enumerate(L) if l.startswith('Codigo do Ativo')][0]
H = [h.strip() for h in L[i].split('\t')]
gerado = next((re.search(r'Gerado em (\S+)', l).group(1) for l in L[:i] if 'Gerado em' in l), None)
P = json.load(open(premf)) if premf and os.path.exists(premf) else {}
series, eventos = {}, []
for l in L[i + 1:]:
    v = [x.strip() for x in l.split('\t')]
    if len(v) < len(H) or not v[0]: continue
    r = dict(zip(H, v))
    qm = iq(r['Quantidade em Mercado']); vna = fnum(r['Valor Nominal Atual'])
    venc = pd(r['Data de Saida / Novo Vencimento']) or pd(r['Data de Vencimento'])
    if qm <= 0 or not venc or venc < HOJE: continue
    c = r['Codigo do Ativo']; saldo = qm * (vna or 0)
    nm, setor = nome(r['Empresa'], r['CNPJ'])
    ix = r['indice']; jt = fnum(r['Juros Criterio Novo - Taxa']); pm = fnum(r['Percentual Multiplicador/Rentabilidade'])
    if ix == 'DI': rem = f'{pm:.2f}% DI'.replace('.', ',') if pm and pm != 100 else (f'DI + {jt:.2f}%'.replace('.', ',') if jt else 'DI')
    elif ix == 'IPCA': rem = f'IPCA + {jt:.2f}%'.replace('.', ',') if jt else 'IPCA'
    elif jt: rem = f'{jt:.2f}% a.a.'.replace('.', ',')
    else: rem = ix
    # juros
    jc = iq(r['Juros Criterio Novo - Cada']); ju = r['Juros Criterio Novo - Unidade'] or 'MES'
    jcar = pd(r['Juros Criterio Novo - Carencia'])
    dj = [d for d in datas(jcar, jc, ju, venc) if d >= HOJE]
    # amortização
    ta = r['Tipo de Amortizacao']; ac = iq(r['Amortizacao - Cada']); au = r['Amortizacao - Unidade'] or 'MES'
    acar = pd(r['Amortizacao - Carencia']); atx = fnum(r['Amortizacao - Taxa'])
    if ta in ('', '-') or not ac:
        da = [venc]; tipo_am = 'bullet'
    else:
        da = datas(acar, ac, au, venc); tipo_am = 'fixo' if 'fixo' in ta.lower() else 'variavel'
    fut = [d for d in da if d >= HOJE]
    if not fut: fut = [venc]
    if tipo_am == 'fixo' and atx:
        w = [atx] * len(fut); w[-1] = max(0, 100 - atx * (len(fut) - 1)) if atx * (len(fut) - 1) < 100 else atx
    else:
        w = [1] * len(fut)
    tw = sum(w) or 1
    pr = P.get(c) or {}
    series[c] = dict(emissor=nm, razao=r['Empresa'], cnpj=r['CNPJ'], setor=setor, emissao=r['Emissao'].lstrip('0'), serie=r['Serie'].lstrip('0') or r['Serie'],
                     isin=r['ISIN'], indexador=ix, remuneracao=rem, lei12431=r['Deb. Incent. (Lei 12.431)'] == 'S', garantia=r['Garantia/Especie'],
                     emitida_em=r['Data de Emissao'], vencimento=venc.strftime('%d/%m/%Y'), saldo=round(saldo), qtd_mercado=qm, vna=vna,
                     juros=(f'a cada {jc} {"meses" if ju == "MES" else "dias"}' if jc else 'no vencimento'), amortizacao=tipo_am,
                     amort_cronograma='SND' if tipo_am != 'variavel' else 'estimado (parcelas iguais)',
                     resgate_antecipado=r['Resgate Antecipado'] == 'S', agente_fiduciario=r['Agente Fiduciario'] or None,
                     premio_resgate=pr.get('premio'), premio_tipo=pr.get('tipo'), premio_fonte=pr.get('fonte'))
    for d in dj:
        eventos.append([d.isoformat(), c, 'Juros', None, None])
    for d, wi in zip(fut, w):
        ult = d == venc
        eventos.append([d.isoformat(), c, 'Vencimento' if ult else 'Amortização', round(saldo * wi / tw), round(100 * wi / tw, 2) if tipo_am != 'bullet' else 100.0])
eventos.sort()
json.dump(dict(gerado=dt.datetime.now().isoformat(timespec='minutes'), fonte=f'SND Características (gerado em {gerado})',
               cols_eventos=['data', 'codigo', 'evento', 'valor_rs', 'pct_saldo'], series=series, eventos=eventos),
          open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(series), 'séries;', len(eventos), 'eventos')
