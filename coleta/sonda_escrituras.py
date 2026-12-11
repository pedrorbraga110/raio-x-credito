"""Sonda: onde estão as escrituras de debêntures nos dados da CVM (IPE e SRE)."""
import csv, io, json, re, zipfile, urllib.request, collections, time, ssl
UA = {'User-Agent': 'Mozilla/5.0 (raio-x-credito coleta)'}
def get(url, data=None, timeout=120, hdr=None):
    h = dict(UA); h.update(hdr or {})
    req = urllib.request.Request(url, data=data, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()
out = open('dados/sonda.txt', 'w')
def p(*a):
    print(*a); print(*a, file=out); out.flush()
cnt = collections.Counter(); amostra = collections.defaultdict(list); cols=None
for a in range(2010, 2027):
    try:
        z = zipfile.ZipFile(io.BytesIO(get(f'https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/IPE/DADOS/ipe_cia_aberta_{a}.zip', timeout=300)))
    except Exception as e:
        p('IPE', a, 'erro', e); continue
    for n in z.namelist():
        for r in csv.DictReader(io.StringIO(z.read(n).decode('latin-1')), delimiter=';'):
            cols = cols or list(r)
            s = ' | '.join((r.get(k) or '') for k in ('Categoria', 'Tipo', 'Especie'))
            if re.search(r'escritura|deb[eê]nt', s + (r.get('Assunto') or ''), re.I):
                k = (a, s[:160]); cnt[k] += 1
                if len(amostra[s[:160]]) < 2: amostra[s[:160]].append({x: r.get(x) for x in r})
p('colunas IPE', cols)
for (a, s), n in sorted(cnt.items()):
    p('IPE', a, n, s)
for s, l in amostra.items():
    p('AMOSTRA', json.dumps(l, ensure_ascii=False)[:1500])
# SRE: endpoints do front
try:
    base = 'https://web.cvm.gov.br/sre-publico-cvm/'
    html = get(base).decode('utf-8', 'ignore')
    p('SRE html', html[:600])
    for js in re.findall(r'src="([^"]+\.js)"', html):
        t = get(base + js).decode('utf-8', 'ignore')
        eps = sorted(set(re.findall(r'["\'`](/?(?:rest/)?sitePublico/[^"\'`]{0,120})', t)))
        p('JS', js, len(t)); [p('  EP', e) for e in eps]
        for m in re.finditer(r'(?i)documento|download|arquivo', t):
            pass
        ctx = sorted(set(m.group(0) for m in re.finditer(r'.{60}(?:download|Documento)[^;]{0,80}', t)))[:80]
        [p('  CTX', c) for c in ctx]
except Exception as e:
    p('SRE erro', e)
