"""Baixa as escrituras e aditamentos de debêntures entregues à CVM (IPE, categoria
"Escrituras e aditamentos de debêntures") dos emissores com séries em circulação na
agenda (dados/agenda_base.json.gz) e guarda só os trechos que importam para a agenda:
cabeçalho (número da emissão), resgate antecipado facultativo, amortização extraordinária,
oferta de resgate antecipado e aquisição facultativa (recompra).

Saída: dados/escrituras_txt.json.gz  {link: {cnpj, data, assunto, emissao, chars, trechos:[...]}}
Incremental: documento já lido não é baixado de novo. Para após LIMITE_MIN minutos
(o próximo disparo continua de onde parou).
"""
import csv, io, json, gzip, os, re, sys, time, zipfile, datetime, base64, subprocess, tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

OUT = 'dados/escrituras_txt.json.gz'
BASE = 'dados/agenda_base.json.gz'
UA = {'User-Agent': 'Mozilla/5.0 (raio-x-credito coleta)'}
LIMITE_MIN = float(os.environ.get('LIMITE_MIN', '150'))
T0 = time.time()


def get(url, tries=4, timeout=120):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))


def texto(b):
    if b[:2] == b'PK':
        z = zipfile.ZipFile(io.BytesIO(b))
        nomes = [n for n in z.namelist() if n.lower().endswith('.pdf')] or z.namelist()
        b = z.read(nomes[0])
    if not b.startswith(b'%PDF'):
        try:
            d = base64.b64decode(b, validate=False)
            if d.startswith(b'%PDF'):
                b = d
        except Exception:
            pass
    if not b.startswith(b'%PDF'):
        try:
            t = b.decode('utf-8')
        except UnicodeDecodeError:
            t = b.decode('latin-1', 'ignore')
        return re.sub(r'<[^>]+>', ' ', t)
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(b); f.flush()
        r = subprocess.run(['pdftotext', '-enc', 'UTF-8', f.name, '-'], capture_output=True, timeout=300)
        return r.stdout.decode('utf-8', 'ignore')


RX = re.compile(r'(?i)resgate\s+antecipado\s+(?:total\s+)?facultativo|resgate\s+facultativo|amortiza[çc][ãa]o\s+(?:extraordin[áa]ria|antecipada)\s+facultativa|amortiza[çc][ãa]o\s+extraordin[áa]ria|oferta\s+(?:facultativa\s+)?de\s+resgate|aquisi[çc][ãa]o\s+facultativa|make[\s-]?whole')


def trechos(t):
    t = re.sub(r'[ \t\r\f\v]+', ' ', t.replace('­', ''))
    t = re.sub(r'\s*\n\s*', '\n', t)
    jan = []
    for m in RX.finditer(t):
        a, b = max(0, m.start() - 400), m.end() + 4000
        if jan and a <= jan[-1][1]:
            jan[-1][1] = max(jan[-1][1], b)
        else:
            jan.append([a, b])
    out, tot = [], 0
    for a, b in jan:
        s = t[a:b]
        if not re.search(r'(?i)pr[êe]mio|multa|valor presente|taxa de desconto|sem (?:o pagamento de )?(?:qualquer )?(?:pr[êe]mio|multa)|n[ãa]o (?:ser[áa]|ser[ãa]o) devido', s):
            continue
        out.append(s); tot += len(s)
        if tot > 60000:
            break
    return out


def lista(cnpjs):
    rows = []
    for a in range(2010, datetime.date.today().year + 1):
        try:
            z = zipfile.ZipFile(io.BytesIO(get(f'https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/IPE/DADOS/ipe_cia_aberta_{a}.zip', timeout=300)))
        except Exception as e:
            print('IPE', a, 'erro', e); continue
        for n in z.namelist():
            for r in csv.DictReader(io.StringIO(z.read(n).decode('latin-1')), delimiter=';'):
                if not (r.get('Categoria') or '').startswith('Escrituras'):
                    continue
                if re.sub(r'\D', '', r.get('CNPJ_Companhia') or '') not in cnpjs:
                    continue
                rows.append(r)
    best = {}
    for r in rows:
        k = r['Link_Download']
        best[k] = r
    return list(best.values())


def main():
    base = json.load(gzip.open(BASE, 'rt', encoding='utf-8'))
    cnpjs = {s['cnpj'].zfill(14) for s in base['series'].values()}
    db = json.load(gzip.open(OUT, 'rt', encoding='utf-8')) if os.path.exists(OUT) else {}
    rows = lista(cnpjs)
    novos = [r for r in rows if r['Link_Download'] not in db]
    novos.sort(key=lambda r: r.get('Data_Entrega') or '', reverse=True)  # mais recentes primeiro
    print(len(rows), 'documentos de', len(cnpjs), 'emissores;', len(novos), 'a baixar', flush=True)

    def um(r):
        t = texto(get(r['Link_Download'], timeout=240))
        return r, t

    feitos = 0
    with ThreadPoolExecutor(6) as ex:
        futs = [ex.submit(um, r) for r in novos]
        for f in as_completed(futs):
            if (time.time() - T0) / 60 > LIMITE_MIN:
                for g in futs: g.cancel()
                print('tempo esgotado; continua no próximo disparo'); break
            try:
                r, t = f.result()
            except Exception as e:
                print('erro', e); continue
            db[r['Link_Download']] = dict(cnpj=re.sub(r'\D', '', r['CNPJ_Companhia']), nome=r['Nome_Companhia'], data=r.get('Data_Referencia'),
                                          entrega=r.get('Data_Entrega'), assunto=(r.get('Assunto') or '')[:300], chars=len(t),
                                          cab=re.sub(r'\s+', ' ', t[:2500]), trechos=trechos(t))
            feitos += 1
            if feitos % 100 == 0:
                print(feitos, 'lidos', round((time.time() - T0) / 60), 'min', flush=True)
                gzip.open(OUT, 'wt', encoding='utf-8').write(json.dumps(db, ensure_ascii=False, separators=(',', ':')))
    gzip.open(OUT, 'wt', encoding='utf-8').write(json.dumps(db, ensure_ascii=False, separators=(',', ':')))
    print('total na base', len(db), '; novos', feitos)


if __name__ == '__main__':
    main()
