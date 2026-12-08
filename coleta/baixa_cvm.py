"""Baixa DFP e ITR da CVM (dados abertos) e grava so as linhas necessarias,
consolidado e individual, ultima versao de cada documento, valores em R$ mil.
Saida: dados/cvm_linhas.tsv.gz"""
import csv, gzip, io, re, urllib.request, zipfile, datetime, os
BASE = 'https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/{d}/DADOS/{d_l}_cia_aberta_{y}.zip'
ANO = datetime.date.today().year
JOBS = [('DFP', y) for y in range(2021, ANO + 1)] + [('ITR', y) for y in (ANO - 1, ANO)]
def keep(dem, conta):
    n = conta.count('.') + 1
    if dem in ('BPA', 'BPP'): return n <= 5
    if dem == 'DRE': return n <= 3
    if dem == 'DVA': return conta.startswith('7.04.01')
    return True  # DFC inteiro
os.makedirs('dados', exist_ok=True)
out = gzip.open('dados/cvm_linhas.tsv.gz', 'wt', encoding='utf-8', compresslevel=9)
w = csv.writer(out, delimiter='\t', lineterminator='\n')
w.writerow(['cd', 'doc', 'dem', 'tipo', 'ref', 'ordem', 'ini', 'fim', 'conta', 'ds', 'vl'])
for doc, y in JOBS:
    url = BASE.format(d=doc, d_l=doc.lower(), y=y)
    try:
        raw = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=300).read()
    except Exception as e:
        print('falhou', url, e); continue
    z = zipfile.ZipFile(io.BytesIO(raw)); n = 0
    for name in z.namelist():
        m = re.match(rf'{doc.lower()}_cia_aberta_(BPA|BPP|DRE|DFC_MI|DFC_MD|DVA)_(con|ind)_\d{{4}}\.csv$', name)
        if not m: continue
        dem, tipo = m.groups()
        rows = list(csv.DictReader(io.TextIOWrapper(z.open(name), encoding='latin-1'), delimiter=';'))
        last = {}
        for r in rows:
            k = (r['CD_CVM'], r['DT_REFER']); v = int(r['VERSAO'])
            if v > last.get(k, -1): last[k] = v
        for r in rows:
            if int(r['VERSAO']) != last[(r['CD_CVM'], r['DT_REFER'])]: continue
            if not keep(dem, r['CD_CONTA']): continue
            try: vl = float(r['VL_CONTA'])
            except ValueError: continue
            if r.get('ESCALA_MOEDA', 'MIL').upper().startswith('UNID'): vl /= 1000
            ordem = 'P' if r['ORDEM_EXERC'].upper().startswith('PEN') else 'U'
            w.writerow([r['CD_CVM'].zfill(6), doc, dem, tipo, r['DT_REFER'], ordem, r.get('DT_INI_EXERC', ''),
                        r['DT_FIM_EXERC'], r['CD_CONTA'], r['DS_CONTA'], round(vl, 2)])
            n += 1
    print(doc, y, n, 'linhas')
out.close()
print('ok', datetime.datetime.utcnow().isoformat())
