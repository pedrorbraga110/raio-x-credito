"""Monta debentures.json para a visão Debêntures do Raio-X.
Uso: python3 -I build_deb.py <pasta_entrada> <data.json do Raio-X> <names.py> <saida.json>
entrada/: planilhas de preços (xlsx, formato ANBIMA) e CSVs "Negócio a negócio" do Boletim Diário da B3."""
import sys, os, re, csv, json, glob, unicodedata, collections, openpyxl, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pares import pares, br
ent, datajson, namespy, out = sys.argv[1:5]
dkey = lambda s: tuple(reversed(s.split('/')))
num = lambda v: v if isinstance(v, (int, float)) else None
# ---- nomes comerciais: reaproveita clean()/OV do names.py do Raio-X
src = open(namespy, encoding='utf-8').read()
src = src.split('\nnames={}')[0].replace("d=json.load(open(S+'data.json'))", "d={'c':[]}")
ns = {}; exec(compile(src, 'names.py', 'exec'), ns)
cvm = json.load(open(datajson))['c']
NJ = os.path.join(os.path.dirname(datajson), 'names.json')
names = json.load(open(NJ)) if os.path.exists(NJ) else {}
def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().upper()
    s = re.sub(r'\(\*+\)', '', s); s = re.sub(r'[^A-Z0-9 ]', ' ', s)
    s = re.sub(r'\b(S ?A|S A|SA|LTDA|CIA|COMPANHIA|EM RECUPERACAO JUDICIAL)\b', ' ', s)
    return ' '.join(s.split())
cvm_by = {}; cvm_cnpj = {}
for x in cvm: cvm_by.setdefault(norm(x[1]), x[0]); cvm_cnpj[re.sub(r'\D', '', x[2] or '')] = x[0]
def nome(rs, cnpj=None):
    cd = cvm_cnpj.get(re.sub(r'\D', '', cnpj or '').zfill(14)) or cvm_by.get(norm(rs))
    if cd and (names.get(cd) or [None])[0]: return names[cd][0], cd, names[cd][1]
    if cd and ns['OV'].get(cd): return ns['OV'][cd], cd, None
    return ns['clean'](re.sub(r'(\s*\(\*+\))+\s*$', '', rs).strip()), cd, None

# ---- SND (debentures.com.br, "Características"): cadastro completo e estoque
SND = {}
for f in sorted(glob.glob(os.path.join(ent, '*.xls'))):
    L = open(f, encoding='latin1').read().splitlines()
    i = [k for k, l in enumerate(L) if l.startswith('Codigo do Ativo')][0]
    H = [h.strip() for h in L[i].split('\t')]
    for l in L[i + 1:]:
        r = [x.strip() for x in l.split('\t')]
        if len(r) == len(H): SND[r[0]] = dict(zip(H, r))   # arquivo mais novo prevalece
def fnum(v):
    v = (v or '').strip()
    if v in ('', '-'): return None
    try: return float(v.replace('.', '').replace(',', '.'))
    except ValueError: return None
def iq(v):
    try: return int(v)
    except (TypeError, ValueError): return 0
AMT = {'-': 'Bullet (no vencimento)'}
def per(cada, un):
    c = iq(cada)
    if not c or not un: return None
    if un == 'MES': return {1: 'mensal', 3: 'trimestral', 6: 'semestral', 12: 'anual'}.get(c, f'a cada {c} meses')
    return f'a cada {c} dias'
def snd_rec(c):
    r = SND.get(c)
    if not r: return None
    qm = iq(r['Quantidade em Mercado']); vna = fnum(r['Valor Nominal Atual']); qe = iq(r['Quantidade Emitida']); vne = fnum(r['Valor Nominal na Emissao'])
    ix = r['indice']; jt = fnum(r['Juros Criterio Novo - Taxa']); pm = fnum(r['Percentual Multiplicador/Rentabilidade'])
    if ix == 'DI': rem = (f'{pm:g}% DI'.replace('.', ',') if pm and pm != 100 else '') + (f'DI + {jt:.4f}%'.replace('.', ',') if jt and (not pm or pm == 100) else (f' + {jt:.4f}%'.replace('.', ',') if jt else '')) or 'DI'
    elif ix == 'IPCA': rem = f'IPCA + {jt:.4f}%'.replace('.', ',') if jt else 'IPCA'
    elif ix in ('PRÉ', 'SEM-ÍNDICE'): rem = f'{jt:.4f}'.replace('.', ',') + '% a.a.' if jt else ix
    else: rem = ix + (f' + {jt:.4f}%'.replace('.', ',') if jt else '')
    ja = r['Juros Criterio Antigo do SND']
    if not jt and ja not in ('', '-'): rem = (rem.split(' + ')[0] if ix not in ('PRÉ', 'SEM-ÍNDICE') else '') + (' + ' if ix not in ('PRÉ', 'SEM-ÍNDICE') else '') + re.sub(r'(?<=\d)\.(?=\d)', ',', ja)
    ta = r['Tipo de Amortizacao']
    amort = AMT.get(ta, ta)
    pa = per(r['Amortizacao - Cada'], r['Amortizacao - Unidade'])
    if ta != '-' and pa: amort += f'; {pa}' + (f', a partir de {r["Amortizacao - Carencia"]}' if r['Amortizacao - Carencia'] not in ('', '-') else '')
    reg = r['Registro CVM da Emissao']
    rito = 'Automático (Res. 160)' if re.match(r'AUT|SREAUT', reg) else 'Esforços restritos (ICVM 476)' if 'DISPENSA' in reg.upper() else 'Registro ordinário' if reg.startswith(('CVM', 'SEP')) else reg
    return dict(rs=r['Empresa'], cnpj=r['CNPJ'], isin=r['ISIN'], em=r['Emissao'].lstrip('0') or r['Emissao'], se=r['Serie'].lstrip('0') or r['Serie'],
        de=r['Data de Emissao'], v=r['Data de Vencimento'], gar=r['Garantia/Especie'], cl=r['Classe'], qe=qe, qm=qm, qt=iq(r['Quantidade em Tesouraria']), qr=iq(r['Quantidade Resgatada']),
        vne=vne, vna=vna, dvna=r['Data Ult. VNA'], est=round(qm * vna, 2) if vna else None, vem=round(qe * vne, 2) if vne else None,
        ix=ix, rem=rem, jur=per(r['Juros Criterio Novo - Cada'], r['Juros Criterio Novo - Unidade']), amort=amort,
        rep=r['Data da Proxima Repactuacao'] if r['Data da Proxima Repactuacao'] not in ('', '-') else None,
        res=r['Resgate Antecipado'] == 'S', lei=r['Deb. Incent. (Lei 12.431)'] == 'S', rito=rito, reg=reg, ato=r['Ato Societario (1)'],
        coord=r['Coordenador Lider'] or None, af=r['Agente Fiduciario'] or None, mand=r['Banco Mandatario'] or None, padr=r['Criterio de Calculo'])

# ---- NTN-B (taxas indicativas ANBIMA de títulos públicos, arquivo diário msAAMMDD.txt, ou CSV do Tesouro)
import datetime as dt
def pdate(s):
    s = s.strip()
    for f in ('%d/%m/%Y', '%Y%m%d', '%Y-%m-%d'):
        try: return dt.datetime.strptime(s, f).date()
        except ValueError: pass
    return None
NB = collections.defaultdict(dict)   # data -> {vencimento: taxa}
for f in sorted(glob.glob(os.path.join(ent, 'ms*.txt')) + glob.glob(os.path.join(ent, 'ntnb*.csv')) + glob.glob(os.path.join(ent, 'ntnb*.txt'))):
    raw = open(f, 'rb').read()
    try: txt = raw.decode('utf-8-sig')
    except UnicodeDecodeError: txt = raw.decode('latin1')
    lines = [l for l in txt.splitlines() if l.strip()]
    sep = '@' if any('@' in l for l in lines[:5]) else ';' if any(';' in l for l in lines[:5]) else '\t'
    hi = next(k for k, l in enumerate(lines) if re.search(r'(?i)t[ií]tulo', l) and sep in l)
    H = [h.strip().lower() for h in lines[hi].split(sep)]
    def col(*ks):
        for k in ks:
            for j, h in enumerate(H):
                if k in h: return j
    cT, cD, cV, cX = col('título', 'titulo', 'tipo'), col('data referencia', 'data referência', 'data base'), col('vencimento'), col('indicativ', 'taxa venda manha', 'taxa compra manha')
    for l in lines[hi + 1:]:
        r = l.split(sep)
        if len(r) <= max(cT, cV, cX) or 'NTN-B' not in r[cT].upper().replace('TESOURO IPCA+ COM JUROS SEMESTRAIS', 'NTN-B').replace('TESOURO IPCA+', 'NTN-B PRINCIPAL'): continue
        if 'PRINCIPAL' in r[cT].upper(): continue
        d = pdate(r[cD]) if cD is not None else None; v = pdate(r[cV]); x = br(r[cX].strip())
        if d and v and x is not None: NB[d][v] = x
MES = {'JAN': 1, 'FEV': 2, 'MAR': 3, 'ABR': 4, 'MAI': 5, 'JUN': 6, 'JUL': 7, 'AGO': 8, 'SET': 9, 'OUT': 10, 'NOV': 11, 'DEZ': 12}
for f in sorted(glob.glob(os.path.join(ent, 'ntnb*.xlsx'))):  # histórico em colunas: "NTN-B AGO-26" ... ; datas numa coluna; taxa em decimal
    rows = list(openpyxl.load_workbook(f, read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))
    hi = next(k for k, r in enumerate(rows) if any(isinstance(x, str) and x.upper().startswith('NTN-B') for x in r))
    cols = {}
    for j, x in enumerate(rows[hi]):
        m = isinstance(x, str) and re.match(r'NTN-B\s+([A-Z]{3})-(\d{2})', x.upper())
        if m: cols[j] = dt.date(2000 + int(m.group(2)), MES[m.group(1)], 15)
    for r in rows[hi + 1:]:
        d = next((x.date() for x in r if isinstance(x, dt.datetime)), None)
        if not d: continue
        for j, v in cols.items():
            if j < len(r) and isinstance(r[j], (int, float)): NB[d][v] = round(r[j] * 100 if r[j] < 1 else r[j], 6)
def ntnb_ref(trade_d, ref_venc, dur_du):
    """Curva da NTN-B do último dia útil anterior ao negócio (D-1) e o vértice de referência."""
    td = pdate(trade_d); ds = sorted(d for d in NB if d < td)
    if not ds: return None
    d = ds[-1]; curve = NB[d]
    v = pdate(ref_venc) if ref_venc else None
    if v not in curve:
        if dur_du:  # vencimento mais próximo do prazo médio do papel
            alvo = td + dt.timedelta(days=dur_du * 365.25 / 252)
            v = min(curve, key=lambda x: abs((x - alvo).days))
        else: return None
    return d.strftime('%d/%m/%Y'), v.strftime('%d/%m/%Y'), curve[v]
# ---- preços (base)
P = {}
for f in sorted(glob.glob(os.path.join(ent, '*.xlsx'))):
    if os.path.basename(f).lower().startswith('ntnb'): continue
    ws = openpyxl.load_workbook(f, read_only=True)['Dados']; rows = list(ws.iter_rows(values_only=True)); H = rows[0]
    for r in rows[1:]:
        r = dict(zip(H, r)); P[(r['Código'], r['Data de referência'])] = r
pdates = sorted({k[1] for k in P}, key=dkey); d1 = pdates[-1]
hist = collections.defaultdict(list)
for (c, d), r in P.items():
    if num(r['Taxa indicativa']) is not None: hist[c].append((d, r['Taxa indicativa']))
B = {}
for (c, d), r in P.items():
    if d != d1: continue
    rs = re.sub(r'(\s*\(\*+\))+\s*$', '', r['Emissor'] or '').strip(); sd = snd_rec(c); nm, cd, setor = nome(r['Emissor'] or '', sd and sd['cnpj'])
    B[c] = dict(c=c, n=nm, rs=rs, cd=cd, st=setor, ix=r['Tipo Remuneração'], rem=r['Remuneração'], v=r['Data de vencimento'],
        tc=num(r['Taxa de compra']), tv=num(r['Taxa de venda']), ti=num(r['Taxa indicativa']), pu=num(r['PU Indicativo']),
        dp=num(r['Desvio padrão']), imin=num(r['Intervalo indicativo mínimo']), imax=num(r['Intervalo indicativo máximo']),
        par=num(r['% PU par']), dur=num(r['Duration']), re=r['% Reúne'] if r['% Reúne'] not in ('--', '') else None,
        ntnb=r['Referência NTN-B'] or None, z=num(r['Z-Spread']), sp=num(r['Spread incentivados s/ gross-up']),
        lei=r['Lei 12.431'] == 'SIM', vna=num(r['VNA']), pp=num(r['PU Par']),
        h=sorted(hist[c], key=lambda x: dkey(x[0])), s=sd, est=sd and sd['est'], gar=sd and sd['gar'])
# ---- negócios
N = {}
for f in sorted(glob.glob(os.path.join(ent, '*.csv'))):
    L = open(f, encoding='utf-8-sig').read().splitlines()
    i = [k for k, l in enumerate(L) if l.startswith('Instrumento financeiro;') or ';Instrumento financeiro;' in l][0]  # alguns arquivos trazem 'Data negócio' na 1ª coluna
    R = list(csv.reader(L[i:], delimiter=';')); h = R[0]
    for r in R[1:]:
        if len(r) != len(h): continue
        n = dict(zip(h, r))
        if n.get('Instrumento financeiro') != 'DEB': continue
        # o código identificador se repete em alguns arquivos: chave = id + papel + quantidade + preço + horário + data
        N[tuple(n[k] for k in ('Cód. identificador do negócio', 'Código IF', 'Quantidade negociada', 'Preço negócio', 'Horário negócio', 'Data negócio'))] = n
N = [n for n in N.values() if 'Cancelado' not in n['Situação negócio']]
pp_, sobras = pares(N)
T = []
for a, b in pp_:
    ta, tb = br(a['Taxa negócio']), br(b['Taxa negócio'])
    hi, lo = (a, b) if ta > tb else (b, a)   # ponta de taxa maior = corretora compra do vendedor
    q = int(br(a['Quantidade negociada'])); pu = (br(a['Preço negócio']) + br(b['Preço negócio'])) / 2
    T.append(dict(c=a['Código IF'], d=a['Data negócio'], h=max(a['Horário negócio'], b['Horário negócio']), q=q,
        t=round((ta + tb) / 2, 4), tvd=br(hi['Taxa negócio']), tcp=br(lo['Taxa negócio']), pu=round(pu, 6), vol=round(q * pu, 2),
        o=a['Origem negócio']))
VOL_MIN = 1_000_000  # regra do Pedro: só negócios a partir de R$ 1 milhão entram na amostra
abaixo = sum(1 for t in T if t['vol'] < VOL_MIN); T = [t for t in T if t['vol'] >= VOL_MIN]
T.sort(key=lambda t: (dkey(t['d']), t['h']), reverse=True)
desc = collections.Counter(n['Código IF'] for n in sobras)
ndates = sorted({n['Data negócio'] for n in N}, key=dkey)
extra = sorted({t['c'] for t in T} - set(B))
for c in sorted(set(extra) | {c for c, r in SND.items() if iq(r['Quantidade em Mercado']) > 0} - set(B)):
    sd = snd_rec(c)  # papel sem taxa ANBIMA: cadastro do SND (ou só do negócio)
    rs = sd['rs'] if sd else next(n['Emissor'] for n in N if n['Código IF'] == c); nm, cd, st = nome(rs, sd and sd['cnpj'])
    B[c] = dict(c=c, n=nm, rs=rs, cd=cd, st=st, ix=None, rem=sd and sd['rem'], v=sd and sd['v'], lei=bool(sd and sd['lei']), fora=not sd, sa=True,
                h=[], s=sd, est=sd and sd['est'], gar=sd and sd['gar'], ixs=sd and sd['ix'])
for t in T:  # spread sobre NTN-B de D-1, subtração exponencial: ((1+taxa)/(1+NTN-B) - 1)
    b = B.get(t['c'])
    if b and (b.get('ix') == 'IPCA SPREAD' or b.get('ixs') == 'IPCA'):
        r = ntnb_ref(t['d'], b.get('ntnb'), b.get('dur'))
        if r: t['nb'] = dict(d=r[0], v=r[1], x=r[2]); t['sp'] = round(((1 + t['t'] / 100) / (1 + r[2] / 100) - 1) * 1e4, 2)
for b in B.values():  # spread da taxa indicativa sobre a NTN-B de referência do mesmo dia
    if b.get('ix') == 'IPCA SPREAD' and b.get('ti') is not None and b.get('ntnb'):
        cur = NB.get(pdate(d1), {}); v = pdate(b['ntnb'])
        if v in cur: b['spi'] = round(((1 + b['ti'] / 100) / (1 + cur[v] / 100) - 1) * 1e4, 2); b['nbx'] = cur[v]
    if b.get('ix') == 'IPCA SPREAD' and b.get('ntnb'):  # histórico do spread da indicativa (gráfico)
        v = pdate(b['ntnb']); sx = lambda x, d: round(((1 + x / 100) / (1 + NB[d][v] / 100) - 1) * 100, 4)
        b['hs'] = [[d, sx(x, pdate(d))] for d, x in b['h'] if v in NB.get(pdate(d), {})]
        cur = NB.get(pdate(d1), {})
        if v in cur and b.get('imin') is not None: b['smin'], b['smax'] = sx(b['imin'], pdate(d1)), sx(b['imax'], pdate(d1))
meta = dict(vmin=VOL_MIN, abaixo=abaixo, nbdates=[d.strftime('%d/%m/%Y') for d in sorted(NB)], snd=len(SND), base=d1, bdates=pdates, ndates=ndates, ntot=len(N), npares=len(pp_), ndesc=len(sobras),
    voltot=round(sum(br(n['Volume financeiro (R$)']) or 0 for n in N), 2), desc=desc)
json.dump(dict(meta=meta, B=list(B.values()), T=T), open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(B), 'papéis', len(T), 'negócios válidos de', len(N), '| ligados à CVM:', sum(1 for b in B.values() if b['cd']))
