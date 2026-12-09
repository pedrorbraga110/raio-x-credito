"""Coleta os fatos relevantes entregues à CVM desde 2026 e resume cada um.

Fonte: dados abertos da CVM (IPE: ipe_cia_aberta_AAAA.zip), que lista os documentos
eventuais protocolados no sistema Empresas.NET / RAD, com o link de download.
Para cada fato relevante novo, baixa o documento, extrai o texto e monta um
resumo extrativo (o trecho que diz o que está sendo comunicado).

Saída: dados/fatos.json  {"gen": ISO, "f": {cd: [[data, assunto, resumo, link, protocolo], ...]}}
É incremental: documentos já resumidos não são baixados de novo.
"""
import gzip, csv, io, json, os, re, sys, time, zipfile, datetime, base64
import urllib.request
from concurrent.futures import ThreadPoolExecutor

OUT = 'dados/fatos.json'
TXT = 'dados/fatos_txt.json.gz'  # texto bruto (início) de cada documento, para refazer resumos sem baixar de novo
ANO0 = 2026
UA = {'User-Agent': 'Mozilla/5.0 (raio-x-credito coleta)'}


def get(url, tries=4, timeout=60):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read()
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def lista():
    rows = []
    ano = datetime.date.today().year
    for a in range(ANO0, ano + 1):
        url = f'https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/IPE/DADOS/ipe_cia_aberta_{a}.zip'
        z = zipfile.ZipFile(io.BytesIO(get(url, timeout=180)))
        for n in z.namelist():
            txt = z.read(n).decode('latin-1')
            for r in csv.DictReader(io.StringIO(txt), delimiter=';'):
                if (r.get('Categoria') or '').strip().lower() != 'fato relevante':
                    continue
                d = (r.get('Data_Entrega') or r.get('Data_Referencia') or '')[:10]
                if d < f'{ANO0}-01-01':
                    continue
                rows.append(r)
    # última versão de cada protocolo
    best = {}
    for r in rows:
        k = r['Protocolo_Entrega']
        if k not in best or int(r.get('Versao') or 0) > int(best[k].get('Versao') or 0):
            best[k] = r
    return list(best.values())


def pdf_text(b):
    if not b.startswith(b'%PDF'):
        try:
            d = base64.b64decode(b, validate=False)
            if d.startswith(b'%PDF'):
                b = d
        except Exception:
            pass
    if not b.startswith(b'%PDF'):
        # alguns documentos vêm em HTML/texto
        try:
            t = b.decode('utf-8')
        except UnicodeDecodeError:
            t = b.decode('latin-1', 'ignore')
        return re.sub(r'<[^>]+>', ' ', t)
    from pypdf import PdfReader
    r = PdfReader(io.BytesIO(b))
    return ' '.join((p.extract_text() or '') for p in r.pages[:4])


CUT = re.compile(r'(?:vem|vêm)?\s*(?:a\s+público\s+)?(?:informar|comunicar|divulgar)\s+(?:aos\s+seus\s+acionistas[^.]{0,80}?)?(?:e\s+)?(?:ao\s+)?mercado(?:\s+em\s+geral)?(?:\s*\([^)]*\))?\s*(?:,|:)?\s*(?:que\s*)?', re.I)
TAIL = re.compile(r'\s(?:A\s+Companhia\s+manterá|A\s+Companhia\s+reitera|A\s+Companhia\s+informa\s+ainda\s+que\s+manterá|Permanecemos|Mais\s+informações|São\s+Paulo,\s+\d|Rio\s+de\s+Janeiro,\s+\d)', re.I)


def assunto(a):
    partes = [x.strip() for x in re.split(r'\|+', a) if x.strip()]
    return partes[0] if partes else ''


def resumo(t, limite=520):
    t = re.sub(r'\s+', ' ', t.replace('­', '')).strip()
    t = re.sub(r'(\w)- (\w)', r'\1\2', t)
    m = CUT.search(t)
    if m and m.end() < len(t) - 40:
        s = t[m.end():].strip(' .,:;-–')
    else:
        i = t.upper().find('FATO RELEVANTE')
        s = t[i + 14:] if i >= 0 else t
        # pula cabeçalho com CNPJ/NIRE/código
        m2 = re.search(r'(?:NIRE|CNPJ|Companhia Aberta|Código CVM)[^A-Z]{0,60}', s)
        if m2 and m2.start() < 300:
            s = s[m2.end():]
    s = s.strip(' .,:;-–')
    s = s[:1].upper() + s[1:]
    mt = TAIL.search(s)
    if mt and mt.start() > 120:
        s = s[:mt.start()]
    if len(s) > limite:
        corte = s[:limite]
        p = max(corte.rfind('. '), corte.rfind('; '))
        s = corte[:p + 1] if p > limite * .5 else corte.rsplit(' ', 1)[0] + '…'
    return s


def main():
    txt = {}
    if os.path.exists(TXT):
        txt = json.loads(gzip.decompress(open(TXT, 'rb').read()))
    rows = lista()
    print('fatos relevantes desde', ANO0, ':', len(rows), '| texto em cache:', sum(r['Protocolo_Entrega'] in txt for r in rows))
    novos = [r for r in rows if r['Protocolo_Entrega'] not in txt]

    def faz(r):
        try:
            t = re.sub(r'\s+', ' ', pdf_text(get(r['Link_Download']))).strip()
            return r['Protocolo_Entrega'], t[:6000]
        except Exception:
            return r['Protocolo_Entrega'], None

    ok = 0
    with ThreadPoolExecutor(4) as ex:
        for k, t in ex.map(faz, novos):
            if t is not None:
                txt[k] = t
                ok += 1
    print('novos baixados:', ok, 'de', len(novos))
    f = {}
    for r in rows:
        k = r['Protocolo_Entrega']
        cd = re.sub(r'\D', '', r.get('Codigo_CVM') or '').zfill(6)
        d = (r.get('Data_Entrega') or r.get('Data_Referencia'))[:10]
        f.setdefault(cd, []).append([d, assunto(r.get('Assunto') or ''), resumo(txt[k]) if txt.get(k) else '', r['Link_Download'], k])
    for v in f.values():
        v.sort(key=lambda x: x[0], reverse=True)
    os.makedirs('dados', exist_ok=True)
    open(TXT, 'wb').write(gzip.compress(json.dumps(txt, ensure_ascii=False).encode(), 9))
    json.dump({'gen': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'), 'f': f},
              open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('empresas com fatos:', len(f))


if __name__ == '__main__':
    main()
