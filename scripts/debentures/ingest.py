"""Coloca na pasta de entrada da visão Debêntures os arquivos que o Pedro encaminha por e-mail.

Uso: python3 ingest.py <pasta com os anexos baixados> <pasta entrada/>
Reconhece cada arquivo pelo conteúdo (não pelo nome) e grava com o nome que o build_deb.py espera:
  - taxas indicativas ANBIMA do dia (dAAmesDD.xls, abas por indexador) -> precos-anbima-DD-MM-AAAA.xlsx (convertido, ver anbima_xls.py)
  - planilha de preços ANBIMA já no formato "Dados" (.xlsx)            -> precos-anbima-<nome>.xlsx
  - Negócio a negócio da B3 (.csv)                                       -> negocio-a-negocio-DD-MM-AAAA[aDD-MM-AAAA].csv
  - histórico de NTN-B (.xlsx com colunas "NTN-B MMM-AA") e msAAMMDD.txt -> ntnb-historico-<datas>.xlsx / ms*.txt
  - características do SND (.xls que é texto com "Codigo do Ativo")      -> snd-caracteristicas-AAAA-MM-DD.xls (a anterior vai para antigos/)
  - planilha de ratings do BBI (.xlsm/.xlsx com aba "Ratings")          -> rating-bbi-AAAA-MM.xlsm (a anterior vai para antigos/)
  - .zip: abre e trata cada arquivo de dentro
Imprime uma linha por arquivo e termina com 'MUDOU' se algo entrou.
"""
import sys, os, re, io, glob, shutil, zipfile, datetime as dt, tempfile, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import openpyxl

src, ent = sys.argv[1:3]
ANT = os.path.join(ent, 'antigos'); os.makedirs(ANT, exist_ok=True)
hoje = dt.date.today()
mudou = []


def aposenta(padrao, novo):
    for f in glob.glob(os.path.join(ent, padrao)):
        if os.path.abspath(f) != os.path.abspath(novo):
            shutil.move(f, os.path.join(ANT, os.path.basename(f)))


def grava(b, nome):
    p = os.path.join(ent, nome)
    if os.path.exists(p) and open(p, 'rb').read() == b:
        print('igual ao que já existe:', nome); return None
    open(p, 'wb').write(b); mudou.append(nome); return p


def datas_csv(txt):
    ds = set(re.findall(r'^(\d{2}/\d{2}/\d{4});', txt, re.M))
    if not ds:  # formato novo: "Data negócio" é a 10ª coluna, depois de "Horário negócio"
        ds = set(re.findall(r';\d{2}:\d{2}:\d{2};(\d{2}/\d{2}/\d{4});', txt))
    ds = sorted(ds, key=lambda s: s[6:] + s[3:5] + s[:2])
    return [d.replace('/', '-') for d in ds]


def trata(nome, b):
    low = nome.lower()
    if low.endswith('.zip'):
        z = zipfile.ZipFile(io.BytesIO(b))
        for n in z.namelist():
            if not n.endswith('/'): trata(os.path.basename(n), z.read(n))
        return
    if b[:8] == b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1':  # .xls binário (OLE): arquivo diário da ANBIMA
        import xlrd, anbima_xls
        wb = xlrd.open_workbook(file_contents=b)
        if 'IPCA_SPREAD' in wb.sheet_names():
            s = wb.sheet_by_name('IPCA_SPREAD')
            d = xlrd.xldate.xldate_as_datetime(s.row_values(3)[1], wb.datemode).strftime('%d-%m-%Y')
            ant = sorted(glob.glob(os.path.join(ent, 'precos-anbima-*.xlsx')), key=os.path.getmtime)
            with tempfile.TemporaryDirectory() as t:
                fx = os.path.join(t, 'a.xls'); open(fx, 'wb').write(b); out = os.path.join(t, 'o.xlsx')
                anbima_xls.main(fx, out, ant[-1] if ant else None)
                if grava(open(out, 'rb').read(), f'precos-anbima-{d}.xlsx'): print('ANBIMA indicativas', d)
            return
        print('xls não reconhecido:', nome); return
    if b[:2] == b'PK':  # xlsx/xlsm
        wb = openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True)
        nomes = [w.title.strip() for w in wb.worksheets]
        if 'Dados' in nomes:
            if grava(b, 'precos-anbima-' + re.sub(r'[^\w.-]', '_', nome)): print('ANBIMA (formato Dados)', nome)
            return
        if any(re.fullmatch(r'ratings?', n, re.I) for n in nomes):
            novo = os.path.join(ent, f'rating-bbi-{hoje:%Y-%m}.xlsm')
            if grava(b, os.path.basename(novo)): aposenta('rating-bbi-*.xls*', novo); print('ratings BBI', os.path.basename(novo))
            return
        rows = list(wb.worksheets[0].iter_rows(values_only=True, max_row=40))
        if any(isinstance(x, str) and x.upper().startswith('NTN-B') for r in rows for x in r):
            allr = list(wb.worksheets[0].iter_rows(values_only=True))
            ds = sorted({x.date() for r in allr for x in r if isinstance(x, dt.datetime)})
            nm = f'ntnb-historico-{ds[0]:%d-%m-%Y}a{ds[-1]:%d-%m-%Y}.xlsx' if ds else 'ntnb-historico-' + re.sub(r'[^\w.-]', '_', nome)
            if grava(b, nm): print('NTN-B', nm)
            return
        print('planilha não reconhecida:', nome, nomes); return
    try: txt = b.decode('utf-8-sig')
    except UnicodeDecodeError: txt = b.decode('latin1')
    if 'Instrumento financeiro;' in txt[:20000]:
        ds = datas_csv(txt)
        nm = 'negocio-a-negocio-' + (ds[0] + (f'a{ds[-1]}' if len(ds) > 1 else '') if ds else re.sub(r'[^\w.-]', '_', nome)) + '.csv'
        if grava(b, nm): print('B3 negócio a negócio', nm)
        return
    if 'Codigo do Ativo' in txt[:5000]:
        novo = os.path.join(ent, f'snd-caracteristicas-{hoje:%Y-%m-%d}.xls')
        if grava(b, os.path.basename(novo)): aposenta('snd-caracteristicas-*.xls', novo); print('SND características', os.path.basename(novo))
        return
    if re.match(r'ms\d{6}\.txt$', low) or re.search(r'(?i)t[ií]tulo.*vencimento', txt[:3000]):
        if grava(b, low if low.startswith('ms') else 'ntnb-' + re.sub(r'[^\w.-]', '_', nome)): print('NTN-B (texto)', nome)
        return
    print('ignorado:', nome)


for f in sorted(glob.glob(os.path.join(src, '*'))):
    if os.path.isfile(f): trata(os.path.basename(f), open(f, 'rb').read())
print('MUDOU' if mudou else 'NADA NOVO', ' '.join(mudou))
