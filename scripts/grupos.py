"""Grupo econômico: controladas (participação de 50% ou mais) de cada companhia aberta que emitem debêntures
ou que também são companhias abertas. Gera dados/grupos.json, lido pela ficha do emissor.

Fonte: item "participações em sociedades" do Formulário de Referência (FRE, embutido em companhias.html), que
traz o nome da controlada e a participação, sem CNPJ. O nome é casado com a razão social e o nome comercial dos
emissores da busca (dados/busca.json: companhias abertas) e do cadastro de debêntures (razão social do SND). Desce até dois níveis
(controlada de controlada, ex.: Cosan > Rumo > Rumo Malha Paulista), multiplicando as participações.

Uso (na raiz do repo, depois de scripts/busca.py): python3 scripts/grupos.py
"""
import json, gzip, base64, re, unicodedata, datetime

def blob(html, bid):
    m = re.search(r'<script type="application/octet-stream" id="%s">([^<]+)</script>' % bid, html)
    return json.loads(gzip.decompress(base64.b64decode(m.group(1))))

def nrm(s):
    s = unicodedata.normalize('NFD', s or '').encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'[^a-z0-9]+', ' ', s)
    s = re.sub(r'\b(s a|sa|ltda|cia|companhia|em recuperacao judicial)\b', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

fre = blob(open('companhias.html', encoding='utf-8').read(), 'b-fre')
bus = json.load(open('dados/busca.json', encoding='utf-8'))
cad = json.load(open('dados/deb_cadastro.json', encoding='utf-8'))['d']
deb = {}
for c, k in cad.items():
    deb.setdefault(k[1], [0, 0.0])
    if (k[6] or 0) > 0:
        deb[k[1]][0] += 1; deb[k[1]][1] += k[6]
# nome normalizado -> emissor (cnpj, nome comercial, código CVM ou None)
idx = {}
for e in bus['E']:
    cnpj, cd = e[4], e[5]
    for n in (e[2], e[1]):
        k = nrm(n)
        if len(k) >= 6:
            idx.setdefault(k, (cnpj, e[1], cd))
for c, k in cad.items():
    for n in (k[10] if len(k) > 10 else '', k[0]):
        kk = nrm(n)
        if len(kk) >= 6:
            idx.setdefault(kk, (k[1], k[0], None))
porcd = {e[5]: e for e in bus['E'] if e[5]}

def subs(cd):
    out = []
    for x in (fre.get(cd) or {}).get('sub', []):
        p = x[4] or 0
        if p < 50:
            continue
        m = idx.get(nrm(x[0]))
        if m and m[2] != cd:
            out.append((m, p))
    return out

G, pai = {}, {}
for cd in fre:
    vis, L = {cd}, []
    for m, p in subs(cd):
        if m[0] in vis:
            continue
        vis.add(m[0]); L.append([m[0], m[1], m[2], round(p, 2), None])
        if m[2]:
            for m2, p2 in subs(m[2]):
                if m2[0] in vis:
                    continue
                vis.add(m2[0]); L.append([m2[0], m2[1], m2[2], round(p * p2 / 100, 2), m[1]])
    L = [x for x in L if x[0] in deb or x[2]]
    if not L:
        continue
    for x in L:
        x += deb.get(x[0], [0, 0.0])
        x[-1] = round(x[-1], 2)
    L.sort(key=lambda x: (-x[6], -x[3]))
    G[cd] = L
    for x in L:
        if x[4] is None and (x[0] not in pai or pai[x[0]][2] < x[3]):
            e = porcd.get(cd)
            pai[x[0]] = [cd, e[1] if e else cd, x[3]]
json.dump({'gen': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
           'cols': ['cnpj', 'nome', 'codigo_cvm', 'participacao_pct', 'via', 'series_em_circulacao', 'estoque_mi'],
           'G': G, 'pai': pai}, open('dados/grupos.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(G), 'grupos,', sum(len(v) for v in G.values()), 'controladas,', sum(1 for v in G.values() for x in v if x[5]), 'com debêntures')
