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


def _sp(w):
    return ' ?'.join(w)


ANC = re.compile(r'\b(?:(?:' + '|'.join(map(_sp, ['informa', 'comunica', 'divulga', 'esclarece', 'anuncia', 'notifica'])) + r'|vem\s+a\s+p[úu]blico|informs?|announces?|provides?|hereby\s+\w+|notifies)\w*\b[^.;]{0,160}?\b(?:' + _sp('mercado') + r'(?:\s+em\s+geral)?|market(?:\s+in\s+general)?|investidores)\b\s*(?:\([^)]{0,40}\))?\s*(?:,\s*)?(?:que\b|that\b|o\s+seguinte\b|the\s+following\b|acerca\b|sobre\b)?|(?:informa|comunica|anuncia)m?\s+que\b|(?:informs?|announces?)\s+that\b)\s*[:,]?\s*', re.I)
DISC = re.compile(r'Este documento pode conter previs.{0,900}?aqui contidas\.?|This (?:document|release) may contain forward.{0,900}?(?:herein|contained)\.?', re.I)
FR = re.compile(r'F ?A ?T ?O\s+R ?E ?L ?E ?V ?A ?N ?T ?E', re.I)
MF = re.compile(r'M ?A ?T ?E ?R ?I ?A ?L\s+F ?A ?C ?T', re.I)
ART = {'o','a','os','as','em','na','no','nas','nos','nesta','neste','na','com','após','apos','conforme','foi','foram','on','in','at','the','following','as','após'}
FOOT = re.compile(r'\s(?:Para mais informações|Mais informações|Rio de Janeiro, \d{1,2} de \w+ de \d{4}\.?$|São Paulo, \d{1,2} de \w+ de \d{4}\.?\s|A Companhia manterá|A Companhia reitera|A Companhia informa ainda que manterá|A Companhia permanece|Permanecemos|Atenciosamente|Este documento pode conter|Este fato relevante tem caráter|Este Fato Relevante (?:é|tem) (?:de )?caráter)', re.I)
DEF = re.compile(r'\s*\((?:[^()]{0,25}[“"][^”"]{1,80}[”"][^()]{0,25}|B3:[^)]{0,40}|“[^”]{0,80}”(?: ou “[^”]{0,60}”)*)\)')
SENT = re.compile(r'(?<!\bNo)(?<!\bnº)(?<!\bMr)(?<!\bMs)(?<!\bSr)(?<!\bSra)(?<!\bart)(?<!\bS\.A)(?<!\bLtda)(?<!\bInc)[.;]\s(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ“"(])')
LEAD = re.compile(r'^(?:(?:o\s+(?:que|quanto)\s+segue|o\s+seu|a\s+sua|it\s+that\s+it|e\s+ao\s+mercado(?:\s+em\s+geral)?|aos\s+seus\s+acionistas|its|their|seus?|suas?|que|that|as follows|o seguinte|conforme segue|os? seguintes?)\b[\s:,.]*)+', re.I)


def assunto(a):
    partes = [x.strip() for x in re.split(r'\|+', a) if x.strip()]
    return partes[0] if partes else ''


def _corta(s, lim):
    if len(s) <= lim:
        return s
    c = s[:lim]
    ps = [m.start() for m in SENT.finditer(c)]
    p = ps[-1] if ps else -1
    return c[:p + 1] if p > lim * .45 else c.rsplit(' ', 1)[0] + '…'


def resumo(t, lim=440):
    t = re.sub(r'\s+', ' ', t.replace('­', '')).strip()
    t = re.sub(r'(\w)- (\w)', r'\1\2', t)
    t = DISC.sub(' ', t)
    mfr = FR.search(t) or MF.search(t)
    i = mfr.start() if mfr else -1
    base = t[i:] if i >= 0 else t

    def depois_cabecalho():
        s = t[mfr.end():] if mfr else base
        m2 = re.search(r'Resolu[çc][ãa]o CVM[^,]{0,60},?[^,]{0,40}?,', s)
        return s[m2.end():] if m2 and m2.end() < 700 else s

    m = ANC.search(base[:2500])
    cands = []
    if m and m.end() < len(base) - 40:
        cands.append(base[m.end():])
    cands.append(depois_cabecalho())
    for s in cands:
        s = DEF.sub('', s)
        s = LEAD.sub('', s.strip(' .,:;-–'))
        w = s.split(' ', 1)[0]
        if w[:1].islower() and w.lower() not in ART and re.search(r'[a-zç](?:ou|eu|iu|am|ará|á)$', w):
            s = 'A companhia ' + s
        s = s[:1].upper() + s[1:]
        mt = FOOT.search(s)
        if mt and mt.start() > 100:
            s = s[:mt.start()]
        s = _corta(s, lim).strip()
        if len(s) >= 80:
            return s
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
