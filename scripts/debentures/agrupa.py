import sys, openpyxl, statistics as st, collections, re
from openpyxl.styles import Font, PatternFill, Alignment
src, out = sys.argv[1], sys.argv[2]
neg_src = sys.argv[3] if len(sys.argv) > 3 else None
ws = openpyxl.load_workbook(src, read_only=True)['Dados']
rows = list(ws.iter_rows(values_only=True)); H = rows[0]
D = [dict(zip(H, r)) for r in rows[1:]]
num = lambda v: v if isinstance(v, (int, float)) else None
dkey = lambda s: tuple(reversed(s.split('/')))
dates = sorted({r['Data de referência'] for r in D}, key=dkey)
d0, d1 = dates[0], dates[-1]
for r in D: r['Emissor'] = re.sub(r'(\s*\(\*+\))+\s*$', '', r['Emissor'] or '').strip()
by = {(r['Código'], r['Data de referência']): r for r in D}
last = [r for r in D if r['Data de referência'] == d1]
# séries com variação
series = []
for r in last:
    a = by.get((r['Código'], d0)); t1 = num(r['Taxa indicativa']); t0 = num(a['Taxa indicativa']) if a else None
    series.append(dict(cod=r['Código'], em=r['Emissor'], idx=r['Tipo Remuneração'], rem=r['Remuneração'], venc=r['Data de vencimento'],
        tx=t1, dur=num(r['Duration']), pupar=num(r['% PU par']), z=num(r['Z-Spread']), lei=r['Lei 12.431'], reune=r['% Reúne'],
        var=round((t1 - t0) * 100, 1) if t1 is not None and t0 is not None else None))
def agg(group_key):
    g = collections.defaultdict(list)
    for s in series: g[group_key(s)].append(s)
    return g
def med(xs):
    xs = [x for x in xs if x is not None]; return round(st.median(xs), 4) if xs else None
wb = openpyxl.Workbook(); NAVY = PatternFill('solid', fgColor='1F2F44'); hf = Font(color='FFFFFF', bold=True)
def sheet(name, head, data, first=False):
    sh = wb.active if first else wb.create_sheet()
    sh.title = name; sh.append(head)
    for c in sh[1]: c.fill = NAVY; c.font = hf; c.alignment = Alignment(wrap_text=True, vertical='center')
    for row in data: sh.append(row)
    sh.freeze_panes = 'A2'; sh.auto_filter.ref = sh.dimensions
    for i, h in enumerate(head):
        sh.column_dimensions[openpyxl.utils.get_column_letter(i + 1)].width = max(10, min(55, len(h) + 4 if i else 45))
# Por emissor x indexador
g = agg(lambda s: (s['em'], s['idx']))
data = sorted([[em, idx, len(v), med([s['tx'] for s in v]), med([s['z'] for s in v]), med([s['dur'] for s in v]),
                med([s['pupar'] for s in v]), med([s['var'] for s in v]), sum(1 for s in v if s['lei'] == 'SIM'),
                sum(1 for s in v if s['reune'] not in ('--', '', None))] for (em, idx), v in g.items()], key=lambda r: (r[0], r[1]))
sheet('Por emissor', ['Emissor', 'Indexador', 'Nº séries', f'Taxa indicativa mediana ({d1})', 'Z-spread mediano', 'Duration mediana (d.u.)',
      '% PU par mediano', f'Variação mediana da taxa {d0}→{d1} (bps)', 'Séries incentivadas (Lei 12.431)', 'Séries com uso do Reúne'], data, first=True)
# Por indexador
g = agg(lambda s: s['idx'])
sheet('Por indexador', ['Indexador', 'Nº séries', 'Nº emissores', 'Taxa indicativa mediana', 'Z-spread mediano', 'Duration mediana (d.u.)', f'Variação mediana {d0}→{d1} (bps)'],
      [[k, len(v), len({s['em'] for s in v}), med([s['tx'] for s in v]), med([s['z'] for s in v]), med([s['dur'] for s in v]), med([s['var'] for s in v])]
       for k, v in sorted(g.items(), key=lambda kv: -len(kv[1]))])
# Maiores variações
mv = sorted([s for s in series if s['var'] is not None], key=lambda s: -abs(s['var']))[:60]
sheet('Maiores variações', ['Código', 'Emissor', 'Indexador', 'Remuneração', 'Vencimento', f'Taxa {d1}', f'Variação {d0}→{d1} (bps)', 'Duration (d.u.)', '% PU par'],
      [[s['cod'], s['em'], s['idx'], s['rem'], s['venc'], s['tx'], s['var'], s['dur'], s['pupar']] for s in mv])
# Séries
sheet('Séries', ['Código', 'Emissor', 'Indexador', 'Remuneração', 'Vencimento', f'Taxa indicativa {d1}', 'Z-spread', 'Duration (d.u.)', '% PU par', '% Reúne', 'Lei 12.431', f'Variação {d0}→{d1} (bps)'],
      [[s['cod'], s['em'], s['idx'], s['rem'], s['venc'], s['tx'], s['z'], s['dur'], s['pupar'], s['reune'], s['lei'], s['var']] for s in sorted(series, key=lambda s: (s['em'], s['cod']))])

# ---------- Negócios (B3, Negócio a negócio) ----------
if neg_src:
    import csv
    L = open(neg_src, encoding='utf-8-sig').read().splitlines()
    i = [k for k, l in enumerate(L) if l.startswith('Instrumento financeiro;')][0]
    R = list(csv.reader(L[i:], delimiter=';')); NH = R[0]
    N = [dict(zip(NH, r)) for r in R[1:] if len(r) == len(NH)]
    br = lambda v: float(v.replace('.', '').replace(',', '.')) if v not in ('', '-', None) else None
    N = [n for n in N if n['Instrumento financeiro'] == 'DEB' and n['Situação negócio'] != 'Cancelado']
    ndates = sorted({n['Data negócio'] for n in N}, key=dkey)
    base = {s['cod']: s for s in series}
    ps = collections.defaultdict(list)
    for n in N: ps[n['Código IF']].append(n)
    def wavg(pairs):
        pairs = [(x, w) for x, w in pairs if x is not None and w]
        sw = sum(w for _, w in pairs); return round(sum(x * w for x, w in pairs) / sw, 4) if sw else None
    S = []
    for cod, v in ps.items():
        b = base.get(cod, {}); vol = sum(br(n['Volume financeiro (R$)']) or 0 for n in v)
        txs = [br(n['Taxa negócio']) for n in v if br(n['Taxa negócio']) is not None]
        tn = wavg([(br(n['Taxa negócio']), br(n['Volume financeiro (R$)'])) for n in v])
        S.append(dict(cod=cod, em=b.get('em') or v[0]['Emissor'], idx=b.get('idx', 'Fora da base'), rem=b.get('rem'), venc=b.get('venc'),
            n=len(v), q=sum(int(br(n['Quantidade negociada']) or 0) for n in v), vol=round(vol, 2),
            pu=wavg([(br(n['Preço negócio']), br(n['Volume financeiro (R$)'])) for n in v]), tn=tn,
            tmin=min(txs) if txs else None, tmax=max(txs) if txs else None, ti=b.get('tx'), dur=b.get('dur'),
            dif=round((tn - b['tx']) * 100, 1) if tn is not None and b.get('tx') is not None and b.get('idx') != 'DI PERCENTUAL' else None,
            lei=b.get('lei')))
    S.sort(key=lambda s: -s['vol'])
    per = f"{ndates[0]}" + (f" a {ndates[-1]}" if len(ndates) > 1 else '')
    tot = sum(s['vol'] for s in S)
    def grp(keyf, label):
        g = collections.defaultdict(list)
        for s in S: g[keyf(s)].append(s)
        out = []
        for k, v in g.items():
            vol = sum(s['vol'] for s in v)
            out.append([*k, len(v), sum(s['n'] for s in v), sum(s['q'] for s in v), round(vol, 2), round(vol / tot * 100, 2),
                        wavg([(s['tn'], s['vol']) for s in v]), wavg([(s['ti'], s['vol']) for s in v]),
                        wavg([(s['dif'], s['vol']) for s in v])])
        return sorted(out, key=lambda r: -r[len(k) + 3])
    hd = ['Nº séries negociadas', 'Nº negócios', 'Quantidade', 'Volume (R$)', '% do volume', 'Taxa negociada média (pond. volume)',
          f'Taxa indicativa média ({d1}, pond.)', 'Negociada − indicativa (bps, pond.)']
    sheet('Negócios por emissor', ['Emissor'] + hd, grp(lambda s: (s['em'],), 'em'))
    sheet('Negócios por indexador', ['Indexador'] + hd, grp(lambda s: (s['idx'],), 'idx'))
    sheet('Negócios por série', ['Código', 'Emissor', 'Indexador', 'Remuneração', 'Vencimento', 'Nº negócios', 'Quantidade', 'Volume (R$)',
          'PU médio (pond.)', 'Taxa negociada média (pond.)', 'Taxa mín.', 'Taxa máx.', f'Taxa indicativa {d1}', 'Negociada − indicativa (bps)',
          'Duration (d.u.)', 'Lei 12.431'],
          [[s['cod'], s['em'], s['idx'], s['rem'], s['venc'], s['n'], s['q'], s['vol'], s['pu'], s['tn'], s['tmin'], s['tmax'], s['ti'], s['dif'], s['dur'], s['lei']] for s in S])
    sheet('Negócios (bruto)', NH, [[n[h] for h in NH] for n in N])
    order = ['Negócios por emissor', 'Negócios por indexador', 'Negócios por série']
    wb._sheets.sort(key=lambda sh: order.index(sh.title) if sh.title in order else 99)
    print('negócios', per, len(N), 'séries', len(S), 'fora da base', sum(1 for s in S if s['idx'] == 'Fora da base'), 'volume', round(tot/1e6, 1), 'mi')
    for s in S[:5]: print(s['cod'], s['em'][:35], s['n'], round(s['vol']/1e6,1), s['tn'], s['ti'], s['dif'])
wb.save(out)
print(len(series), 'séries', len({s['em'] for s in series}), 'emissores', d0, d1, 'sem taxa:', sum(s['tx'] is None for s in series))
for s in mv[:5]: print(s['cod'], s['em'][:40], s['var'])
