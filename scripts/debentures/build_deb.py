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
cvm_by = {}
for x in cvm: cvm_by.setdefault(norm(x[1]), x[0])
def nome(rs):
    cd = cvm_by.get(norm(rs))
    if cd and (names.get(cd) or [None])[0]: return names[cd][0], cd, names[cd][1]
    if cd and ns['OV'].get(cd): return ns['OV'][cd], cd, None
    return ns['clean'](re.sub(r'(\s*\(\*+\))+\s*$', '', rs).strip()), cd, None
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
    rs = re.sub(r'(\s*\(\*+\))+\s*$', '', r['Emissor'] or '').strip(); nm, cd, setor = nome(r['Emissor'] or '')
    B[c] = dict(c=c, n=nm, rs=rs, cd=cd, st=setor, ix=r['Tipo Remuneração'], rem=r['Remuneração'], v=r['Data de vencimento'],
        tc=num(r['Taxa de compra']), tv=num(r['Taxa de venda']), ti=num(r['Taxa indicativa']), pu=num(r['PU Indicativo']),
        dp=num(r['Desvio padrão']), imin=num(r['Intervalo indicativo mínimo']), imax=num(r['Intervalo indicativo máximo']),
        par=num(r['% PU par']), dur=num(r['Duration']), re=r['% Reúne'] if r['% Reúne'] not in ('--', '') else None,
        ntnb=r['Referência NTN-B'] or None, z=num(r['Z-Spread']), sp=num(r['Spread incentivados s/ gross-up']),
        lei=r['Lei 12.431'] == 'SIM', vna=num(r['VNA']), pp=num(r['PU Par']),
        h=sorted(hist[c], key=lambda x: dkey(x[0])))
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
for c in extra:  # papel negociado que não está na base de preços
    rs = next(n['Emissor'] for n in N if n['Código IF'] == c); nm, cd, st = nome(rs)
    B[c] = dict(c=c, n=nm, rs=rs, cd=cd, st=st, ix=None, fora=True, h=[])
meta = dict(base=d1, bdates=pdates, ndates=ndates, ntot=len(N), npares=len(pp_), ndesc=len(sobras),
    voltot=round(sum(br(n['Volume financeiro (R$)']) or 0 for n in N), 2), desc=desc)
json.dump(dict(meta=meta, B=list(B.values()), T=T), open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(B), 'papéis', len(T), 'negócios válidos de', len(N), '| ligados à CVM:', sum(1 for b in B.values() if b['cd']))
