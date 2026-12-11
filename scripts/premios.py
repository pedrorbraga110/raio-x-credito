"""Lê os trechos das escrituras (dados/escrituras_txt.json.gz) e classifica o prêmio de
resgate antecipado facultativo de cada emissão, casando com as séries da agenda.

Uso: python3 -I premios.py <escrituras_txt.json.gz> <agenda_base.json.gz> <saida premios.json>
Saída: {codigo: {tipo, premio, desde, oferta_resgate, aquisicao, fonte, data_doc, trecho}}
"""
import sys, re, json, gzip, collections, unicodedata

esc, agf, out = sys.argv[1:4]
E = json.load(gzip.open(esc, 'rt', encoding='utf-8'))
A = json.load(gzip.open(agf, 'rt', encoding='utf-8'))

ORD = {'primeira': 1, 'segunda': 2, 'terceira': 3, 'quarta': 4, 'quinta': 5, 'sexta': 6, 'sétima': 7, 'setima': 7, 'oitava': 8, 'nona': 9,
       'décima': 10, 'decima': 10, 'vigésima': 20, 'vigesima': 20, 'trigésima': 30, 'trigesima': 30, 'quadragésima': 40, 'quadragesima': 40,
       'quinquagésima': 50, 'quinquagesima': 50}
def ordinal(s):
    s = s.lower().replace('-', ' ')
    tot = 0
    for w in s.split():
        if w in ORD: tot += ORD[w]
    return tot or None
RX_EM = re.compile(r'(?i)(\d{1,3})\s*[ªaº°]\s*(?:\(\s*([a-zçéíáóúâêô\s-]+?)\s*\)\s*)?emiss[ãa]o')
RX_EMW = re.compile(r'(?i)\b((?:(?:d[ée]cima|vig[ée]sima|trig[ée]sima|quadrag[ée]sima|quinquag[ée]sima)\s*)?(?:primeira|segunda|terceira|quarta|quinta|sexta|s[ée]tima|oitava|nona|d[ée]cima|vig[ée]sima|trig[ée]sima)?)\s+emiss[ãa]o')
def emissao(d):
    for s in (d.get('assunto') or '', d.get('cab') or ''):
        m = RX_EM.search(s)
        if m: return int(m.group(1))
        for m in RX_EMW.finditer(s):
            n = ordinal(m.group(1))
            if n: return n
    return None

def pct(s):
    try: return float(s.replace('.', '').replace(',', '.'))
    except ValueError: return None
P = r'(\d{1,2}(?:,\d{1,6})?)\s*%'
def limpa(t): return re.sub(r'\s+', ' ', t)

RAF = re.compile(r'(?i)resgate\s+antecipado\s+(?:total\s+)?facultativo|resgate\s+facultativo|resgate\s+antecipado\s+facultativo\s+total')
NOPE = re.compile(r'(?i)n[ãa]o\s+(?:ser[áa]|haver[áa])\s+(?:permitid[oa]|admitid[oa]|realizad[oa])?\s*(?:o\s+)?resgate\s+antecipado\s+facultativo|vedad[oa]\s+(?:o\s+)?resgate\s+antecipado\s+facultativo|n[ãa]o\s+poder[áa]\s+realizar\s+(?:o\s+)?resgate\s+antecipado\s+facultativo')
CORTE = re.compile(r'(?i)\s\d{1,2}\.\d{1,2}(?:\.\d{1,2})?\.?\s+(?:Oferta\s+(?:Facultativa\s+)?de\s+Resgate|Aquisi[çc][ãa]o\s+Facultativa|Vencimento\s+Antecipado|Amortiza[çc][ãa]o\s+Extraordin[áa]ria\s+Obrigat)')
SER = {1: 'primeira', 2: 'segunda', 3: 'terceira', 4: 'quarta', 5: 'quinta', 6: 'sexta', 7: 's[ée]tima', 8: 'oitava', 9: 'nona', 10: 'd[ée]cima'}
def rx_serie(n):
    return re.compile(r'(?i)(?:' + SER.get(n, 'xx') + r'|' + str(n) + r'\s*[ªa]|' + str(n) + r'\s*\([^)]{3,15}\))\s+s[ée]rie')
def janelas(trs):
    ws = []
    for t in trs:
        t = limpa(t)
        for m in RAF.finditer(t):
            w = t[m.start(): m.start() + 7000]
            c = CORTE.search(w, 500)
            if c: w = w[:c.start()]
            sc = 0
            if re.search(r'(?i)poder[áa][^.]{0,250}?(?:realizar|optar|efetuar)[^.]{0,120}?resgate', w[:900]): sc += 3
            if re.search(r'(?i)valor devido|valor do resgate|ser[áa] equivalente', w[:3000]): sc += 3
            if re.search(r'(?i)pr[êe]mio|valor presente', w[:4000]): sc += 2
            if re.search(r'(?i)tribut|imposto|evento tribut', w[:400]): sc -= 4
            if re.search(r'(?i)oferta de resgate', w[:150]): sc -= 3
            ws.append((sc, w))
    ws.sort(key=lambda x: -x[0])
    return ws
def por_serie(w, n):
    """% associado à série n numa lista '(i) 1,18% ... Primeira Série, (ii) ...'."""
    r = rx_serie(n)
    for m in re.finditer(P + r'[^%;]{0,110}?', w):
        if r.search(w[m.end(): m.end() + 120]) and not re.search(P, w[m.end(): m.end() + 60]):
            return pct(m.group(1))
    return None

def classifica(trs, serie=None):
    """Devolve (tipo, premio_texto, desde, trecho) do resgate antecipado facultativo."""
    ws = janelas(trs)
    if not ws:
        if any(NOPE.search(limpa(t)) for t in trs): return ('Não permite resgate facultativo', None, None, None)
        return None
    if serie:
        rs = rx_serie(serie)
        esp = [x for x in ws if rs.search(x[1][:260]) and x[0] >= 6]
        if esp: ws = esp + ws
    sc, w = ws[0]
    if sc < 3:
        if any(NOPE.search(limpa(t)) for t in trs): return ('Não permite resgate facultativo', None, None, None)
        return ('Cláusula não localizada', None, None, w[:800])
    desde = None
    m = re.search(r'(?i)a\s+partir\s+d[eoa]\s+(?:\(inclusive\)\s+)?(\d{1,2}\s+de\s+[a-zç]+\s+de\s+\d{4}|\d{1,2}/\d{1,2}/\d{4}|\d{1,3}[ºo°]?\s*\([^)]*\)\s*m[êe]s|\d{1,3}[ºo°]\s*m[êe]s|Data de Emiss[ãa]o)', w[:1500])
    if m: desde = m.group(1)
    elif re.search(r'(?i)prazo m[ée]dio ponderado m[íi]nimo de 4', w[:1500]): desde = 'após prazo médio de 4 anos (Lei 12.431)'
    elif re.search(r'(?i)a qualquer (?:tempo|momento)', w[:900]): desde = 'a qualquer tempo'
    m2 = re.search(r'(?i)ou seja,?\s+(?:a partir de\s+|em\s+|no dia\s+)?(\d{1,2}\s+de\s+[a-zç]+\s+de\s+\d{4})', w[:1500])
    if m2 and desde and 'mês' in desde: desde += f' ({m2.group(1)})'
    mw = re.search(r'(?i)valor presente|taxa de desconto|o maior (?:valor )?entre|soma dos valores|FVP', w)
    if mw:
        base = re.search(r'(?i)(NTN[\s-]?B|Tesouro IPCA|NTN[\s-]?F|Tesouro Prefixado|DI\s*Futuro|DI1|Taxa DI)', w)
        b = base.group(1).upper().replace(' ', '-') if base else None
        if b and b.startswith('TESOURO-IPCA'): b = 'NTN-B'
        if b and b.startswith('TESOURO-PREFIXADO'): b = 'NTN-F'
        if b and re.match(r'NTN-?B', b): b = 'NTN-B'
        v = por_serie(w, serie) if serie else None
        if v is None:
            x = re.search(r'(?i)(?:redutor|sobretaxa|spread|acrescid[ao] (?:exponencialmente )?de|somad[ao] (?:a|de)|mais|menos|subtra[íi]d[ao] de|deduzid[ao] de)[^%]{0,80}?' + P, w)
            v = pct(x.group(1)) if x else None
        sinal = '−' if re.search(r'(?i)redutor|menos|subtra[íi]d|deduzid|\s-\s*\[?redutor', w) else '+'
        txt = 'Make-whole: maior entre o PU par e o valor presente dos fluxos' + (f' à {b}' if b else '') + (f' {sinal} {v:.2f}%'.replace('.', ',') if v is not None and v < 10 else '')
        return ('Make-whole', txt, desde, w[:2500])
    if re.search(r'(?i)sem (?:o pagamento de |a incid[êe]ncia de )?(?:qualquer )?(?:pr[êe]mio|multa)|n[ãa]o ser[áa] devido (?:qualquer |nenhum )?pr[êe]mio|sem pr[êe]mio', w[:2500]) and not re.search(r'(?i)pr[êe]mio (?:flat |de resgate[^.]{0,40})?(?:equivalente|correspondente|de \d|incidente)', w[:3500]):
        return ('Sem prêmio', 'Sem prêmio (PU par)', desde, w[:1500])
    vd = re.search(r'(?i)valor devido|corresponder[áa]|ser[áa] equivalente', w)
    if vd and not re.search(r'(?i)pr[êe]mio', w) :
        return ('Sem prêmio', 'Sem prêmio (PU par)', desde, w[:1500])
    aa = re.search(r'(?i)pr[êe]mio[^.;]{0,250}?' + P + r'\s*(?:\([^)]*\)\s*)?(?:ao ano|a\.a\.)', w) or re.search(r'(?i)' + P + r'\s*(?:\([^)]*\)\s*)?(?:ao ano|a\.a\.)[^.;]{0,120}?(?:prazo remanescente|duration|dias [úu]teis)', w)
    tab = re.findall(r'(?i)(?:at[ée]|de|entre|a partir d[eo])[^%]{0,120}?\d{4}[^%]{0,80}?' + P, w)
    vals = [pct(v) for v in tab if pct(v) is not None and pct(v) < 20]
    vs = por_serie(w, serie) if serie else None
    if aa or re.search(r'(?i)pr[êe]mio ao ano|prazo remanescente', w):
        dur = re.search(r'(?i)duration|prazo m[ée]dio remanescente', w)
        if aa or vals or vs:
            if len(vals) >= 2 and not aa:
                return ('Ao ano × prazo (decrescente)', ' / '.join(f'{x:.2f}%'.replace('.', ',') for x in vals[:8]) + ' a.a. × ' + ('duration' if dur else 'prazo remanescente'), desde, w[:2500])
            v = vs if vs is not None else pct(aa.group(1)) if aa else vals[0]
            return ('Ao ano × prazo', f'{v:.2f}%'.replace('.', ',') + ' a.a. × ' + ('duration' if dur else 'prazo remanescente'), desde, w[:2000])
    if len(vals) >= 2:
        return ('Flat decrescente', ' / '.join(f'{x:.2f}%'.replace('.', ',') for x in vals[:8]), desde, w[:2500])
    if vs is not None and vs < 20:
        return ('Flat', f'{vs:.2f}% flat'.replace('.', ','), desde, w[:1800])
    fl = re.search(r'(?i)pr[êe]mio[^.;]{0,250}?' + P, w)
    if fl and pct(fl.group(1)) is not None and pct(fl.group(1)) < 20:
        return ('Flat', f'{pct(fl.group(1)):.2f}% flat'.replace('.', ','), desde, w[:1800])
    if re.search(r'(?i)pr[êe]mio[^.;]{0,80}?(?:caso exista|a ser oferecido|que venha a ser oferecido|n[ãa]o poder[áa] ser negativo)|eventual pr[êe]mio', w) and not re.search(r'(?i)pr[êe]mio (?:flat |ao ano |de resgate antecipado facultativo )?(?:equivalente|correspondente|incidente)', w):
        return ('Só oferta de resgate (prêmio a definir)', 'Prêmio a definir pela emissora na oferta', desde, w[:1800])
    return ('Prêmio não lido', None, desde, w[:2500])

def outros(trs):
    of = any(re.search(r'(?i)oferta\s+(?:facultativa\s+)?de\s+resgate', t) for t in trs)
    aq = any(re.search(r'(?i)aquisi[çc][ãa]o\s+facultativa', t) for t in trs)
    return of, aq

# agrupa documentos por (cnpj, emissão)
grp = collections.defaultdict(list)
for link, d in E.items():
    n = emissao(d)
    d['link'] = link; d['em'] = n
    grp[(d['cnpj'].zfill(14), n)].append(d)
res = {}
idx = collections.defaultdict(list)
for c, s in A['series'].items():
    try: em = int(s['emissao'])
    except ValueError: continue
    idx[(s['cnpj'].zfill(14), em)].append(c)
stats = collections.Counter()
RUIM = ('Cláusula não localizada', 'Prêmio não lido')
for k, codigos in idx.items():
    docs = grp.get(k)
    if not docs:
        continue
    docs.sort(key=lambda d: (d.get('entrega') or d.get('data') or ''), reverse=True)
    of = aq = False
    for d in docs:
        o, a = outros(d['trechos']); of |= o; aq |= a
    for c in codigos:
        se = A['series'][c]['serie']
        sn = int(se) if se.isdigit() else None
        best = None
        for d in docs:   # aditamento mais recente que trate do resgate; senão a escritura
            r = classifica(d['trechos'], sn)
            if not r: continue
            if r[0] not in RUIM: best = (r, d); break
            if not best: best = (r, d)
        if best:
            (tipo, txt, desde, tr), d = best
        else:
            tipo, txt, desde, tr, d = 'Sem cláusula de resgate facultativo', None, None, None, docs[0]
        multi = se == 'UNI' or not any(rx_serie(2).search(limpa(t)) for t in d['trechos'])
        espec = bool(sn and tr and rx_serie(sn).search(tr[:300]))
        conf = 'alta' if (multi or espec) and tipo not in RUIM else 'média (emissão com várias séries: conferir a série)' if tipo not in RUIM else 'baixa'
        res[c] = dict(tipo=tipo, confianca=conf, premio=txt, desde=desde, oferta_resgate=of, aquisicao_facultativa=aq,
                      fonte='Escritura/aditamento (CVM IPE)', data_doc=d.get('data'), link=d['link'], assunto=d.get('assunto'), docs=len(docs), trecho=tr)
        stats[tipo] += 1
json.dump(res, open(out, 'w'), ensure_ascii=False, indent=0)
print(len(res), 'séries com escritura;', dict(stats))
