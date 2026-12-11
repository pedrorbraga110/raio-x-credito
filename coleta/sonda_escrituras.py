"""Sonda 2: documentos de oferta no SRE e texto das escrituras (IPE) — prêmio de resgate."""
import csv, io, json, re, zipfile, urllib.request, collections, time
UA = {'User-Agent': 'Mozilla/5.0 (raio-x-credito coleta)', 'Accept': 'application/json, text/plain, */*',
      'Content-Type': 'application/json', 'Referer': 'https://web.cvm.gov.br/sre-publico-cvm/'}
def get(url, data=None, timeout=120):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=UA), timeout=timeout) as r:
                return r.read()
        except Exception as e:
            if i == 3: raise
            time.sleep(3 * (i + 1))
out = open('dados/sonda.txt', 'w')
def p(*a):
    print(*a); print(*a, file=out); out.flush()
from pypdf import PdfReader
def texto(b):
    if b[:2] == b'PK':
        z = zipfile.ZipFile(io.BytesIO(b)); p('   zip:', z.namelist()[:5])
        b = z.read(z.namelist()[0])
    if b.startswith(b'%PDF'):
        return ' '.join((pg.extract_text() or '') for pg in PdfReader(io.BytesIO(b)).pages)
    return b[:200].decode('latin-1')
RX = re.compile(r'(?i)(resgate antecipado facultativo|oferta de resgate antecipado|amortiza[çc][ãa]o extraordin[áa]ria|aquisi[çc][ãa]o facultativa)')
def trechos(t):
    t = re.sub(r'\s+', ' ', t)
    p('   chars', len(t))
    for m in list(re.finditer(r'(?i)pr[êe]mio', t))[:6]:
        p('   PREMIO>', t[max(0, m.start()-350):m.start()+450])
    m = re.search(r'(?i)resgate antecipado facultativo total', t)
    if m: p('   RAF>', t[m.start():m.start()+1500])
B = 'https://web.cvm.gov.br/sre-publico-cvm/rest/'
try:
    lst = json.loads(get(B + 'sitePublico/pesquisar/detalhado', json.dumps({'tipoOferta': 'OFERTA_REGULAR', 'opa': False, 'modalidade': 'TODAS', 'pagina': 1, 'tamanhoPagina': 400, 'direcaoOrdenacao': 'DESC', 'colunaOrdenacao': 'data'}).encode()))
    itens = lst.get('content') or lst.get('lista') or lst if isinstance(lst, list) else lst
    if isinstance(itens, dict):
        p('chaves lista', list(itens)[:20]); itens = next(v for v in itens.values() if isinstance(v, list))
    p('item0', json.dumps(itens[0], ensure_ascii=False)[:1500])
    debs = [x for x in itens if re.search(r'(?i)deb[êe]nt', json.dumps(x, ensure_ascii=False))]
    p('ofertas', len(itens), 'debentures', len(debs))
    feitos = 0
    for x in debs[:12]:
        i = x.get('id') or x.get('idRequerimento')
        docs = json.loads(get(B + f'sitePublico/pesquisar/documentosPublicados/{i}'))
        p('OFERTA', i, x.get('nomeEmissor') or x.get('emissor'), '|', [(d.get('idDocumento'), d.get('nome')) for d in (docs if isinstance(docs, list) else docs.get('lista', []))][:30])
        for d in (docs if isinstance(docs, list) else []):
            if feitos < 4 and re.search(r'(?i)escritura|termo de emiss', d.get('nome') or ''):
                b = get(B + f"download/zip/nome/arquivos/identificadores/{d['idDocumento']}", timeout=180)
                p('  DOC', d.get('nome'), len(b)); trechos(texto(b)); feitos += 1
                break
        time.sleep(1)
    rq = json.loads(get(B + f"sitePublico/pesquisar/requerimento/{debs[0].get('id')}"))
    nomes = set()
    for g in rq.get('grupos', []):
        for s in g.get('series', []):
            for l in (s.get('loteFinal'), s.get('loteInicial')):
                for c in (l or {}).get('camposCadastrados', []): nomes.add(c.get('campoNome'))
    p('CAMPOS', sorted(nomes))
except Exception as e:
    import traceback; p('SRE erro', traceback.format_exc())
# IPE: escrituras recentes
try:
    z = zipfile.ZipFile(io.BytesIO(get('https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/IPE/DADOS/ipe_cia_aberta_2026.zip', timeout=300)))
    rows = [r for n in z.namelist() for r in csv.DictReader(io.StringIO(z.read(n).decode('latin-1')), delimiter=';') if r['Categoria'].startswith('Escrituras')]
    p('IPE escrituras 2026', len(rows))
    for r in rows[-4:]:
        p('IPE', r['Nome_Companhia'], r['Assunto'][:120])
        trechos(texto(get(r['Link_Download'], timeout=180)))
except Exception as e:
    import traceback; p('IPE erro', traceback.format_exc())
