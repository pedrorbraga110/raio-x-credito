"""Índice da busca global (Ctrl+K) do CreditDash: dados/busca.json.

Junta companhias abertas (companhias.html), emissores e códigos de debêntures (dados/deb_cadastro.json),
fundos e gestores (dados/fundos.json e dados/holders.json). Rodar na raiz do repositório depois de atualizar qualquer uma dessas bases:
    python3 scripts/busca.py
"""
import json, gzip, base64, re, datetime

def blob(html, bid):
    m = re.search(r'<script type="application/octet-stream" id="%s">([^<]+)</script>' % bid, html)
    return json.loads(gzip.decompress(base64.b64decode(m.group(1))))

h = open('companhias.html', encoding='utf-8').read()
data, nm = blob(h, 'b-data'), blob(h, 'b-nm')
dig = lambda s: re.sub(r'\D', '', s or '').zfill(14)
E, porcnpj = [], {}
for c in data['c']:
    cd, rs, cnpj, setor = c[0], c[1], dig(c[2]), c[3]
    n, st = (nm.get(cd) or [None, None])
    ps = c[12] if len(c) > 12 else []
    rec = next((p[3] for p in reversed(ps) if p[1] in ('A', 'L') and p[3] is not None), None) if ps else None
    porcnpj[cnpj] = len(E)
    E.append([cd, n or rs.title(), rs, st or setor, cnpj, cd, round((rec or 0) * 1e6)])
cad = json.load(open('dados/deb_cadastro.json', encoding='utf-8'))
D = []
for code, k in sorted(cad['d'].items()):
    emissor, cnpj, setor, ix = k[0], dig(k[1]), k[2], k[3]
    if cnpj not in porcnpj:
        porcnpj[cnpj] = len(E)
        E.append(['e' + cnpj, emissor, emissor, setor, cnpj, None, 0])
    i = porcnpj[cnpj]
    if E[i][5] is None: E[i][6] += round((k[6] or 0) * 1e6)
    D.append([code, i, ix or ''])
fu = json.load(open('dados/fundos.json', encoding='utf-8'))
ho = json.load(open('dados/holders.json', encoding='utf-8'))
G = sorted(set(fu['G']) | set(ho['G']))
F = [[f[0], fu['G'][f[1]], f[8], round(f[6] or 0, 2)] for f in fu['F']]
out = dict(gen=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), E=E, D=D, F=F, G=G)
json.dump(out, open('dados/busca.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(E), 'emissores', len(D), 'debêntures', len(F), 'fundos', len(G), 'gestores')
