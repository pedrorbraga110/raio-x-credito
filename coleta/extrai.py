"""Le dados/cvm_linhas.tsv.gz e monta a base bruta no formato do painel
(cvm.json.gz: F, gen, c{cd: [nome, cnpj, src, setor, sit, cat, merc, ctrl, aud, sitem, P]}).
Regra: em cada periodo usa o CONSOLIDADO quando existe; o individual so entra
quando a companhia nao entregou consolidado naquele periodo.
Uso: python extrai.py linhas.tsv.gz meta_antiga.json.gz saida.json.gz"""
import csv, gzip, json, re, sys, collections, datetime
F = ['rec','cpv','lb','ebit','da','rf','rfr','rfd','lair','ir','ll','at','ac','cx','apl','apllp','cr','est','imob','intg',
     'pc','forn','ecp','pnc','elp','pl','arrcp','arrlp','arrdiv','pldiv','fco','fci','fcf','vc','capex','jp','div','capt','amort','arrp','arrdcp','arrdlp','rsac']
src, meta_src, out = sys.argv[1:4]
csv.field_size_limit(10**7)
# docs[(cd, tipo, doc, ref)] -> {dem: {(ordem, ini, fim, conta): (ds, vl)}}
docs = collections.defaultdict(lambda: collections.defaultdict(dict))
with gzip.open(src, 'rt', encoding='utf-8') as f:
    r = csv.reader(f, delimiter='\t'); next(r)
    for cd, doc, dem, tipo, ref, ordem, ini, fim, conta, ds, vl in r:
        docs[(cd, tipo, doc, ref)][dem][(ordem, ini, fim, conta)] = (ds, float(vl))
def norm(s):
    import unicodedata
    return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
def tops(items, pred):
    """soma as contas que casam com pred sem contar filhas de contas ja somadas"""
    hit = sorted([c for c in items if pred(c, norm(items[c][0]))], key=lambda c: c.count('.'))
    tot, got = 0.0, []
    for c in hit:
        if any(c.startswith(g + '.') for g in got): continue
        got.append(c); tot += items[c][1]
    return tot if got else None
def leaves(items, root, pred):
    tot, n = 0.0, 0
    for c, (ds, v) in items.items():
        if not c.startswith(root + '.'): continue
        if any(o.startswith(c + '.') for o in items): continue  # so folhas
        if pred(norm(ds), v): tot += v; n += 1
    return tot if n else None
RSAC = re.compile(r'risco sacado|fornecedor(es)? conveni|\bconvenio\b|confirming|forfait|financiamento de fornecedores|cessao de creditos? (por|de) fornecedores|alongamento de fornecedores|fornecedores - conveni')
def period(dems, ordem, fim):
    """extrai os campos de um periodo (ordem U/P, data fim) de um documento"""
    def acc(dem, flow):
        res = {}
        rows = dems.get(dem, {})
        cand = [(k, v) for k, v in rows.items() if k[0] == ordem and k[2] == fim]
        if flow and cand:  # varios inicios (trimestre e acumulado): fica o acumulado (menor inicio)
            ini = min(k[1] for k, _ in cand if k[1]) if any(k[1] for k, _ in cand) else ''
            cand = [(k, v) for k, v in cand if k[1] == ini]
        for k, v in cand: res[k[3]] = v
        return res, (cand[0][0][1] if cand else '')
    dre, ini = acc('DRE', True); dva, _ = acc('DVA', True)
    dfc, ini2 = acc('DFC_MI', True)
    if not dfc: dfc, ini2 = acc('DFC_MD', True)
    bpa, _ = acc('BPA', False); bpp, _ = acc('BPP', False)
    g = lambda d, c: d[c][1] if c in d else None
    v = {}
    for k, c in [('rec','3.01'),('cpv','3.02'),('lb','3.03'),('ebit','3.05'),('rf','3.06'),('rfr','3.06.01'),('rfd','3.06.02'),('lair','3.07'),('ir','3.08')]:
        v[k] = g(dre, c)
    v['ll'] = g(dre, '3.11') if '3.11' in dre else g(dre, '3.09')
    v['da'] = g(dva, '7.04.01')
    for k, c in [('at','1'),('ac','1.01'),('cx','1.01.01'),('apl','1.01.02'),('cr','1.01.03'),('est','1.01.04'),('imob','1.02.03'),('intg','1.02.04')]:
        v[k] = g(bpa, c)
    v['apllp'] = tops({c: x for c, x in bpa.items() if c.startswith('1.02.01.')}, lambda c, ds: 'aplica' in ds)
    for k, c in [('pc','2.01'),('forn','2.01.02'),('ecp','2.01.04'),('pnc','2.02'),('elp','2.02.01')]:
        v[k] = g(bpp, c)
    v['pl'] = g(bpp, '2.03') if '2.03' in bpp else g(bpp, '2.07')
    arr = lambda c, ds: bool(re.search(r'arrendament|direito de uso|lease', ds))
    v['arrdiv'] = tops({c: x for c, x in bpp.items() if c.startswith('2.01.04.') or c.startswith('2.02.01.')}, arr)
    v['arrdcp'] = tops({c: x for c, x in bpp.items() if c.startswith('2.01.04.')}, arr)
    v['arrdlp'] = tops({c: x for c, x in bpp.items() if c.startswith('2.02.01.')}, arr)
    v['arrcp'] = tops({c: x for c, x in bpp.items() if c.startswith('2.01.') and not c.startswith('2.01.04')}, arr)
    v['arrlp'] = tops({c: x for c, x in bpp.items() if c.startswith('2.02.') and not c.startswith('2.02.01')}, arr)
    v['pldiv'] = tops({c: x for c, x in bpp.items() if c.startswith('2.01.')}, lambda c, ds: bool(re.search(r'dividend|juros sobre (o )?capital', ds)) and 'receb' not in ds)
    for k, c in [('fco','6.01'),('fci','6.02'),('fcf','6.03'),('vc','6.05')]:
        v[k] = g(dfc, c)
    v['capex'] = leaves(dfc, '6.02', lambda ds, x: x < 0 and bool(re.search(r'imobilizad|intangive|capex|investimentos? em ativo|ativo fixo|direito de concess|ativo de contrato|ativos? de concess|infraestrutura', ds)) and not re.search(r'venda|alienac|receb|baixa', ds))
    v['jp'] = leaves(dfc, '6', lambda ds, x: x < 0 and 'juros' in ds and bool(re.search(r'pag|liquid|amortiz', ds)) and not re.search(r'arrendament|direito de uso|capital proprio|sobre (o )?capital', ds))
    v['div'] = leaves(dfc, '6.03', lambda ds, x: x < 0 and bool(re.search(r'dividend|juros sobre (o )?capital|jcp', ds)))
    v['capt'] = leaves(dfc, '6.03', lambda ds, x: x > 0 and bool(re.search(r'capta|emprestimo|financiamento|debenture|ingresso|emissao|notas|bonds|cri|cra', ds)) and not re.search(r'\ba[cç]oes\b|acoes|capital social|aumento de capital', ds) and not RSAC.search(ds))
    v['amort'] = leaves(dfc, '6.03', lambda ds, x: x < 0 and bool(re.search(r'amortiza|pagamento|liquidac|quitac', ds)) and bool(re.search(r'emprestimo|financiamento|debenture|divida|principal|notas|bonds|cri|cra|amortiza', ds)) and not re.search(r'juros|arrendament|direito de uso|dividend', ds) and not RSAC.search(ds))
    v['rsac'] = leaves(dfc, '6.03', lambda ds, x: bool(RSAC.search(ds)) and not re.search(r'juros|\bempr|deben|\bdeb\.|arrend', ds))
    v['arrp'] = leaves(dfc, '6', lambda ds, x: x < 0 and bool(re.search(r'arrendament|direito de uso|lease', ds)))
    return v, ini or ini2
def has_data(v): return any(v.get(k) not in (None, 0) for k in ('rec', 'at', 'll'))
meta = json.load(gzip.open(meta_src))
comps = {}
by_cd = collections.defaultdict(list)
for key in docs: by_cd[key[0]].append(key)
for cd, keys in by_cd.items():
    P, used = {}, collections.Counter()
    # exercicios (DFP): um por data de referencia
    for doc in ('DFP',):
        refs = sorted({k[3] for k in keys if k[2] == doc})
        for ref in refs:
            best = None
            for tipo in ('con', 'ind'):
                k = (cd, tipo, doc, ref)
                if k not in docs: continue
                v, ini = period(docs[k], 'U', ref)
                if has_data(v): best = (tipo, v, ini); break
            if best:
                P['A|' + ref] = [best[2]] + [best[1].get(f) for f in F]; used[best[0]] += 1
    # ITR mais recente: acumulado atual (U) e mesmo acumulado do ano anterior (P)
    refs = sorted({k[3] for k in keys if k[2] == 'ITR'})
    if refs:
        ref = refs[-1]
        for tipo in ('con', 'ind'):
            k = (cd, tipo, 'ITR', ref)
            if k not in docs: continue
            vu, iu = period(docs[k], 'U', ref)
            if not has_data(vu): continue
            # comparativo: fluxos do ano anterior (mesma data um ano antes)
            prev = str(int(ref[:4]) - 1) + ref[4:]
            vp, ip = period(docs[k], 'P', prev)
            P['Q|' + ref] = [iu] + [vu.get(f) for f in F]
            if has_data(vp) or any(vp.get(f) is not None for f in ('rec', 'fco')):
                P['Q|' + prev] = [ip] + [vp.get(f) for f in F]
            used[tipo] += 1
            break
    if not P: continue
    m = meta['c'].get(cd)
    if not m: continue  # mantem o universo atual do painel
    src_t = 'con' if used['con'] and not used['ind'] else ('ind' if not used['con'] else 'mix')
    comps[cd] = m[:2] + [src_t] + m[3:10] + [P]
res = {'F': ['ini'] + F, 'gen': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'c': comps}
json.dump(res, gzip.open(out, 'wt', encoding='utf-8'))
c = collections.Counter(v[2] for v in comps.values())
print(len(comps), dict(c), 'sem coleta nova:', len(set(meta['c']) - set(comps)))
