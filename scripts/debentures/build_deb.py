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
    elif ix in ('PRÉ', 'SEM-ÍNDICE'): rem = f'{jt:.4f}% a.a.'.replace('.', ',') if jt else ix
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
# ---- preços (base)
P = {}
for f in sorted(glob.glob(os.path.join(ent, '*.xlsx'))):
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
    i = [k for k, l in enumerate(L) if l.startswith('Instrumento financeiro;')][0]
    R = list(csv.reader(L[i:], delimiter=';')); h = R[0]
    for r in R[1:]:
        if len(r) != len(h) or r[0] != 'DEB': continue
        n = dict(zip(h, r)); N[n['Cód. identificador do negócio']] = n
N = [n for n in N.values() if n['Situação negócio'] != 'Cancelado']
pp_, sobras = pares(N)
T = []
for a, b in pp_:
    ta, tb = br(a['Taxa negócio']), br(b['Taxa negócio'])
    hi, lo = (a, b) if ta > tb else (b, a)   # ponta de taxa maior = corretora compra do vendedor
    q = int(br(a['Quantidade negociada'])); pu = (br(a['Preço negócio']) + br(b['Preço negócio'])) / 2
    T.append(dict(c=a['Código IF'], d=a['Data negócio'], h=max(a['Horário negócio'], b['Horário negócio']), q=q,
        t=round((ta + tb) / 2, 4), tvd=br(hi['Taxa negócio']), tcp=br(lo['Taxa negócio']), pu=round(pu, 6), vol=round(q * pu, 2),
        o=a['Origem negócio']))
T.sort(key=lambda t: (dkey(t['d']), t['h']), reverse=True)
desc = collections.Counter(n['Código IF'] for n in sobras)
ndates = sorted({n['Data negócio'] for n in N}, key=dkey)
extra = sorted({t['c'] for t in T} - set(B))
for c in sorted(set(extra) | {c for c, r in SND.items() if iq(r['Quantidade em Mercado']) > 0} - set(B)):
    sd = snd_rec(c)  # papel sem taxa ANBIMA: cadastro do SND (ou só do negócio)
    rs = sd['rs'] if sd else next(n['Emissor'] for n in N if n['Código IF'] == c); nm, cd, st = nome(rs, sd and sd['cnpj'])
    B[c] = dict(c=c, n=nm, rs=rs, cd=cd, st=st, ix=None, rem=sd and sd['rem'], v=sd and sd['v'], lei=bool(sd and sd['lei']), fora=not sd, sa=True,
                h=[], s=sd, est=sd and sd['est'], gar=sd and sd['gar'], ixs=sd and sd['ix'])
meta = dict(snd=len(SND), base=d1, bdates=pdates, ndates=ndates, ntot=len(N), npares=len(pp_), ndesc=len(sobras),
    voltot=round(sum(br(n['Volume financeiro (R$)']) or 0 for n in N), 2), desc=desc)
json.dump(dict(meta=meta, B=list(B.values()), T=T), open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(B), 'papéis', len(T), 'negócios válidos de', len(N), '| ligados à CVM:', sum(1 for b in B.values() if b['cd']))
