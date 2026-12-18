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
    if os.path.basename(f).lower().startswith(('ntnb', 'rating')): continue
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
    if os.path.basename(f).lower().startswith(('ntnb', 'rating')): continue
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
# pedido do Pedro (17/12): boleta grande de UMA PONTA (nenhuma outra do mesmo papel, dia e quantidade) entra na amostra com o selo u=1
UMA_PONTA_MIN = 10_000_000
_qd = collections.Counter((n['Código IF'], n['Data negócio'], n['Quantidade negociada']) for n in N)
uma_ponta = set()
for n in sobras:
    q = int(br(n['Quantidade negociada']) or 0); pu = br(n['Preço negócio']); tx = br(n['Taxa negócio'])
    if _qd[(n['Código IF'], n['Data negócio'], n['Quantidade negociada'])] != 1 or tx is None or not pu or q * pu < UMA_PONTA_MIN: continue
    uma_ponta.add(id(n))
    T.append(dict(c=n['Código IF'], d=n['Data negócio'], h=n['Horário negócio'], q=q, t=round(tx, 4), tvd=None, tcp=None,
        pu=round(pu, 6), vol=round(q * pu, 2), o=n['Origem negócio'], u=1))
# ---- boletas (todas as pontas, por papel) para a visão Negócios; últimos BL_DIAS pregões
BL_DIAS = 10
st_par = {}
for a_, b_ in pp_:
    vol_ = int(br(a_['Quantidade negociada'])) * (br(a_['Preço negócio']) + br(b_['Preço negócio'])) / 2
    for n_ in (a_, b_): st_par[id(n_)] = 1 if vol_ >= VOL_MIN else 2   # 1 = par válido; 2 = par abaixo de R$ 1 mi; 0 = sem par; 3 = uma ponta grande (na amostra)
bl_dias = sorted({n['Data negócio'] for n in N}, key=dkey)[-BL_DIAS:]
ORIG, SIT, BL = [], [], collections.defaultdict(list)
def _ix(L, v):
    if v not in L: L.append(v)
    return L.index(v)
for n in N:
    if n['Data negócio'] not in bl_dias: continue
    BL[n['Código IF']].append([n['Data negócio'], n['Horário negócio'], int(br(n['Quantidade negociada']) or 0), br(n['Preço negócio']),
        br(n['Taxa negócio']), br(n['Volume financeiro (R$)']), _ix(ORIG, n['Origem negócio']), _ix(SIT, n['Situação negócio']), 3 if id(n) in uma_ponta else st_par.get(id(n), 0)])
for v in BL.values(): v.sort(key=lambda x: (dkey(x[0]), x[1]), reverse=True)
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
for c, L in BL.items():  # spread s/ NTN-B (D-1) de cada boleta IPCA+: x[9] = spread em bps, x[10] = [dia da curva, vencimento, taxa]
    b = B.get(c)
    if not (b and (b.get('ix') == 'IPCA SPREAD' or b.get('ixs') == 'IPCA')): continue
    ref = {}
    for x in L:
        if x[0] not in ref: ref[x[0]] = ntnb_ref(x[0], b.get('ntnb'), b.get('dur'))
        r = ref[x[0]]
        if r and x[4] is not None: x += [round(((1 + x[4] / 100) / (1 + r[2] / 100) - 1) * 1e4, 2), list(r)]
for b in B.values():  # spread da taxa indicativa sobre a NTN-B de referência do mesmo dia
    if b.get('ix') == 'IPCA SPREAD' and b.get('ti') is not None and b.get('ntnb'):
        cur = NB.get(pdate(d1), {}); v = pdate(b['ntnb'])
        if v in cur: b['spi'] = round(((1 + b['ti'] / 100) / (1 + cur[v] / 100) - 1) * 1e4, 2); b['nbx'] = cur[v]
    if b.get('ix') == 'IPCA SPREAD' and b.get('ntnb'):  # histórico do spread da indicativa (gráfico)
        v = pdate(b['ntnb']); sx = lambda x, d: round(((1 + x / 100) / (1 + NB[d][v] / 100) - 1) * 100, 4)
        b['hs'] = [[d, sx(x, pdate(d))] for d, x in b['h'] if v in NB.get(pdate(d), {})]
        cur = NB.get(pdate(d1), {})
        if v in cur and b.get('imin') is not None: b['smin'], b['smax'] = sx(b['imin'], pdate(d1)), sx(b['imax'], pdate(d1))
# ---- ratings (planilha que o Pedro sobe: entrada/rating*.xlsx|csv; código IF ou CNPJ + uma coluna de rating por agência)
MOODY = {'aaa': 'AAA', 'aa1': 'AA+', 'aa2': 'AA', 'aa3': 'AA-', 'a1': 'A+', 'a2': 'A', 'a3': 'A-', 'baa1': 'BBB+', 'baa2': 'BBB', 'baa3': 'BBB-',
         'ba1': 'BB+', 'ba2': 'BB', 'ba3': 'BB-', 'b1': 'B+', 'b2': 'B', 'b3': 'B-', 'caa1': 'CCC+', 'caa2': 'CCC', 'caa3': 'CCC-', 'ca': 'CC', 'c': 'C'}
ESC = ['AAA', 'AA+', 'AA', 'AA-', 'A+', 'A', 'A-', 'BBB+', 'BBB', 'BBB-', 'BB+', 'BB', 'BB-', 'B+', 'B', 'B-', 'CCC+', 'CCC', 'CCC-', 'CC', 'C', 'RD', 'SD', 'D']
def rnorm(v):  # 'brAA+', 'AA+(bra)', 'AA+.br', 'Aa1.br', 'AA+ (exp)' -> 'AA+'
    t = re.sub(r'^\(P\)|\(.*?\)|\.br\b|^br|\bbr\b|\s|\*|-?(sf|exp|p|pre)$', '', str(v or '').strip(), flags=re.I)
    if not t: return None
    if t.lower() in MOODY and (re.search(r'\d', t) or t in ('Aaa', 'Ca')): return MOODY[t.lower()]
    t = t.upper()
    return t if t in ESC else None
RT = {}; RT_CNPJ = {}
def rdate(v):
    if hasattr(v, 'year'): return v.strftime('%Y-%m-%d')
    m = re.match(r'(?:(\d{1,2})/)?(\d{1,2})/(\d{4})', str(v or '').strip())
    return f'{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1) or 1):02d}' if m else ''
RTRX = re.compile(r'rating|fitch|moody|s&p|standard', re.I)
def rt_tables(f):  # devolve (linhas, índice do cabeçalho) de cada aba com código/CNPJ + coluna de rating
    if f.endswith('.csv'):
        txt = open(f, encoding='utf-8-sig', errors='replace').read(); dl = ';' if txt.count(';') > txt.count(',') else ','
        sheets = [list(csv.reader(txt.splitlines(), delimiter=dl))]
    else:
        wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
        wss = [ws for ws in wb.worksheets if re.fullmatch(r'ratings?', ws.title.strip(), re.I)] or wb.worksheets  # planilha do BBI: só a aba "Ratings"
        sheets = [[list(r) for r in ws.iter_rows(values_only=True)] for ws in wss]
    for rows in sheets:
        for hi, r in enumerate(rows[:30]):
            H = [str(x or '').strip() for x in r]
            if any(RTRX.search(h) for h in H) and any(re.search(r'c[oó]digo|ticker|cnpj', h, re.I) for h in H):
                yield rows, hi; break
        else: continue
        if len(sheets) > 1: break
for f in sorted(glob.glob(os.path.join(ent, 'rating*.xlsx')) + glob.glob(os.path.join(ent, 'rating*.xlsm')) + glob.glob(os.path.join(ent, 'rating*.csv'))):
    for rows, hi in rt_tables(f):
        H = [str(x or '').strip() for x in rows[hi]]
        ic = next((i for i, h in enumerate(H) if re.search(r'c[oó]digo|ticker', h, re.I) and not re.search(r'cnpj', h, re.I)), None)
        ij = next((i for i, h in enumerate(H) if re.search(r'cnpj', h, re.I)), None)
        ia = next((i for i, h in enumerate(H) if re.search(r'ag[eê]ncia', h, re.I)), None)
        idt = next((i for i, h in enumerate(H) if re.fullmatch(r'data', h, re.I)), None)
        IR = [i for i, h in enumerate(H) if RTRX.search(h) and not re.search(r'ag[eê]ncia|data|perspectiva|outlook|gen[eé]rica|universal|equivalente', h, re.I)]
        for r in rows[hi + 1:]:
            r = list(r) + [None] * (len(H) + 2)
            for i in IR:
                nt = rnorm(r[i])
                if not nt: continue
                ag = (str(r[ia]).strip() if ia is not None and r[ia] else re.sub(r'(?i)rating\s*', '', H[i]).strip()) or 'Rating'
                dt = rdate(r[idt]) if idt is not None else rdate(r[i + 1])
                e = (ag, nt, str(r[i]).strip(), dt)
                if ic is not None and r[ic]: RT.setdefault(str(r[ic]).strip().upper(), []).append(e)
                elif ij is not None and r[ij]: RT_CNPJ.setdefault(re.sub(r'\D', '', str(r[ij])).zfill(14), []).append(e)
# comunicados de rating que as próprias companhias entregam à CVM (coleta/ratings_cvm.py, no Actions): complementa a planilha
DADOS = os.environ.get('CREDITDASH_DADOS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'dados')
fr = os.path.join(DADOS, 'ratings_cvm.json'); ncvm = 0
if os.path.exists(fr):
    J = json.load(open(fr, encoding='utf-8')); ix = {c: i for i, c in enumerate(J['cols'])}
    for r in J['r']:
        if not r[ix['nota']]: continue
        RT_CNPJ.setdefault(r[ix['cnpj']], []).append((r[ix['agencia']], r[ix['nota']], r[ix['nota_raw']] + ' [CVM]', r[ix['data']])); ncvm += 1
print('ratings da CVM (comunicados):', ncvm)
nrt = 0
for b in B.values():
    L = RT.get(b['c'], []) + RT_CNPJ.get(re.sub(r'\D', '', (b.get('s') or {}).get('cnpj') or '').zfill(14), [])
    if not L: continue
    K = {}
    for x in L:  # por agência fica só a nota mais recente
        if x[0] not in K or x[3] > K[x[0]][3]: K[x[0]] = x
    L = list(K.values())
    # regra: o rating mais recente entre as agências; sem data, o pior
    b['rt'] = max(L, key=lambda x: (x[3], -ESC.index(x[1])))[1] if any(x[3] for x in L) else max((x[1] for x in L), key=ESC.index)
    b['rtx'] = ' · '.join(f'{a} {raw}' + (f' ({d[8:10]}/{d[5:7]}/{d[:4]})' if d else '') for a, _, raw, d in L); b['rtf'] = 'papel' if RT.get(b['c']) else 'emissor'; nrt += 1
print('ratings:', nrt, 'séries com rating')
# ---- base do BBI (aba "database" da planilha de ratings): setor padronizado e complementos de cadastro
DB = {}
for f in sorted(glob.glob(os.path.join(ent, 'rating*.xlsx')) + glob.glob(os.path.join(ent, 'rating*.xlsm'))):
    wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
    ws = next((w for w in wb.worksheets if w.title.strip().lower() == 'database'), None)
    if ws is None: continue
    rows = list(ws.iter_rows(values_only=True))
    hi = next(i for i, r in enumerate(rows[:10]) if any(str(x or '').strip() == 'Código do Ativo' for x in r))
    H = [re.sub(r'\s+', ' ', str(x or '')).strip() for x in rows[hi]]
    col = lambda pat: next((i for i, h in enumerate(H) if re.search(pat, h, re.I)), None)
    ic, ist, iga, iest, iem, ilei, iaf = col(r'^C[oó]digo do Ativo'), col(r'^Setor'), col(r'^Garantia'), col(r'^Estoque'), col(r'^Emiss[aã]o \(R\$'), col(r'^Lei 12'), col(r'^Agente Fiduci')
    for r in rows[hi + 1:]:
        if not r[ic]: continue
        v = lambda i: (None if i is None or r[i] in (None, '', '-', ' -') or str(r[i]).startswith('#') else r[i])
        DB[str(r[ic]).strip().upper()] = dict(st=v(ist) and str(v(ist)).strip(), gar=v(iga) and re.sub(r'\s+', ' ', str(v(iga))).strip(),
            est=num(v(iest)), em=num(v(iem)), lei=v(ilei), af=v(iaf))
if DB:
    cnpj = lambda b: re.sub(r'\D', '', (b.get('s') or {}).get('cnpj') or '')[:8]
    by_em, by_st = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for b in B.values():
        d = DB.get(b['c'])
        if d and d['st']:
            if cnpj(b): by_em[cnpj(b)][d['st']] += 1
            by_st[b.get('st')][d['st']] += 1
    nst = collections.Counter()
    for b in B.values():
        d = DB.get(b['c']) or {}
        b['sub'] = b.get('st')  # setor detalhado do cadastro CVM fica como subsetor
        if d.get('st'): b['st'] = d['st']; nst['papel'] += 1
        elif cnpj(b) and by_em.get(cnpj(b)): b['st'] = by_em[cnpj(b)].most_common(1)[0][0]; nst['emissor'] += 1
        elif b.get('sub') and by_st.get(b['sub']): b['st'] = by_st[b['sub']].most_common(1)[0][0]; nst['de-para'] += 1
        else: b['st'] = None
        if b.get('est') is None and d.get('est') is not None: b['est'] = round(d['est'] * 1e6, 2); b['estbbi'] = True
        if not b.get('gar') and d.get('gar'): b['gar'] = d['gar']
    print('setor BBI:', dict(nst), 'base BBI:', len(DB))
# ---- correções de setor (revisão do Pedro, 11/12): ajustes por emissor e regras por nome para quem ficou genérico
AJ = {}
fa = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'setores_ajustes.csv')
if os.path.exists(fa):
    for r in csv.DictReader(open(fa, encoding='utf-8'), delimiter=';'): AJ[r['Emissor'].strip()] = r['Setor'].strip()
REGRAS = [(r'securitiz', 'Financeiro'), (r'institui[cç][aã]o de pagamento|\bbank\b|banco|leasing|agibank', 'Financeiro'),
    (r'saneamento|[áa]guas d|ambiental alagoas', 'Saneamento'), (r'usina|a[çc][uú]car|[áa]lcool|bioenerg|agroind', 'Agronegócios'),
    (r'rodovi|via brasil|via raposo|vi[aá]ria|log[ií]stic|via[çc][aã]o|linhas a[ée]reas', 'Transporte e Logística'),
    (r'ultragaz|g[áa]s natural|petr[óo]leo', 'Petróleo e Gás'),
    (r'energ|e[óo]lic|solar|transmiss|gera[çc][aã]o|ventos|wind|\bute\b|termo|hidrel|\bpch\b|genco|helexia|thopen|urbeluz', 'Energia Elétrica'),
    (r'telecom|fibra|tower|torre|winity', 'TI e Telecomunica\u00e7\u00f5es'), (r'ambiental', 'Ambiental'), (r'shopping', 'Adm Shopping Centers'),
    (r'col[ée]gio|educa', 'Educacional'), (r'parque|resort|marina|arena|est[áa]dio', 'Lazer'), (r've[íi]culos|automotiva|confec|vulcabras', 'Comércio Varejista')]
naj = collections.Counter()
for b in B.values():
    if b['n'] in AJ:
        if b.get('st') != AJ[b['n']]: b['stbbi'] = b.get('st'); b['st'] = AJ[b['n']]; naj['ajuste'] += 1
    elif b.get('st') in (None, 'Outros', 'Empr. e Part.'):
        t = unicodedata.normalize('NFC', (b['n'] + ' ' + (b.get('rs') or '')).lower())
        for rx, st in REGRAS:
            if re.search(rx, t): b['stbbi'] = b.get('st'); b['st'] = st; naj['regra'] += 1; break
print('setor ajustado:', dict(naj))
# ---- marcação nos fundos (carteira CDA da CVM, dados/holders.json): PU = valor a mercado / quantidade de cada fundo
fh = os.path.join(DADOS, 'holders.json'); npf = 0; pfref = None
if os.path.exists(fh):
    H = json.load(open(fh, encoding='utf-8')); pfref = H['ref']; PUS = collections.defaultdict(list)
    for cod, fu, v, _, q in H['P']:
        if fu >= 0 and q and q > 0 and v > 0: PUS[H['C'][cod]].append(v * 1e6 / q)
    for b in B.values():
        L = sorted(PUS.get(b['c'], []))
        if not L: continue
        md = L[len(L) // 2] if len(L) % 2 else (L[len(L) // 2 - 1] + L[len(L) // 2]) / 2
        L = [x for x in L if 0.5 * md <= x <= 1.5 * md]  # tira quantidade/valor inconsistentes
        b['pf'] = dict(m=pfref, pu=round(md, 6), mn=round(L[0], 6), mx=round(L[-1], 6), n=len(L)); npf += 1
print('PU nos fundos (CDA', pfref, '):', npf, 'papéis')
meta = dict(pfref=pfref, vmin=VOL_MIN, upmin=UMA_PONTA_MIN, nup=len(uma_ponta), abaixo=abaixo, nbdates=[d.strftime('%d/%m/%Y') for d in sorted(NB)], snd=len(SND), base=d1, bdates=pdates, ndates=ndates, ntot=len(N), npares=len(pp_), ndesc=len(sobras),
    voltot=round(sum(br(n['Volume financeiro (R$)']) or 0 for n in N), 2), desc=desc)
json.dump(dict(meta=meta, B=list(B.values()), T=T, BL=BL, BLo=ORIG, BLs=SIT, BLd=bl_dias), open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(B), 'papéis', len(T), 'negócios válidos de', len(N), '| ligados à CVM:', sum(1 for b in B.values() if b['cd']))
