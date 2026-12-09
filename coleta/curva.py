"""Curva de juros (pré e real) pelas taxas dos títulos públicos do Tesouro Direto.

Fonte: Tesouro Transparente, "Taxas dos Títulos Ofertados pelo Tesouro Direto"
(PrecoTaxaTesouroDireto.csv, dados abertos). Usa a taxa de resgate (venda) da manhã,
que existe para todo título em circulação. Grava dados/curva.json:
  T = [[tipo, vencimento AAAA-MM-DD]], datas = [AAAA-MM-DD], R = [[taxa % por título ou null]].
"""
import csv, io, json, os, re, sys, unicodedata, urllib.request, datetime as dt

URL = ('https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/'
       'resource/796d2059-14e9-44e3-80c9-2d9e30b405c1/download/PrecoTaxaTesouroDireto.csv')
DESDE = '2020-01-01'
OUT = 'dados/curva.json'
TIPOS = {  # nome no arquivo (sem acento, minúsculo) -> código
    'tesouro prefixado': 'LTN',
    'tesouro prefixado com juros semestrais': 'NTN-F',
    'tesouro ipca+': 'NTN-B Principal',
    'tesouro ipca+ com juros semestrais': 'NTN-B',
}


def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode()
    return re.sub(r'\s+', ' ', s).strip().lower()


def data(s):
    s = s.strip()
    if '/' in s:
        d, m, a = s.split('/')
        return f'{a}-{int(m):02d}-{int(d):02d}'
    return s[:10]


def num(s):
    s = (s or '').strip().replace('.', '').replace(',', '.') if ',' in (s or '') else (s or '').strip()
    try:
        return float(s)
    except ValueError:
        return None


def main():
    req = urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0 (raio-x-credito)'})
    raw = urllib.request.urlopen(req, timeout=300).read()
    txt = raw.decode('utf-8-sig', 'replace') if raw[:3] == b'\xef\xbb\xbf' else raw.decode('latin-1')
    linhas = txt.splitlines()
    diag = [f'bytes {len(raw)}, linhas {len(linhas)}', 'cabeçalho: ' + linhas[0], 'exemplo: ' + linhas[1]]
    rd = csv.DictReader(io.StringIO(txt), delimiter=';')
    cab = {norm(c): c for c in rd.fieldnames}
    c_tipo = cab.get('tipo titulo')
    c_venc = cab.get('data vencimento')
    c_base = cab.get('data base')
    c_tx = cab.get('taxa venda manha') or cab.get('taxa compra manha')
    c_tx2 = cab.get('taxa compra manha')
    if not all([c_tipo, c_venc, c_base, c_tx]):
        sys.exit('colunas não reconhecidas: ' + str(rd.fieldnames))
    tipos_vistos = {}
    pos = {}  # (data, tipo, venc) -> taxa
    for r in rd:
        nt = norm(r[c_tipo]); tipos_vistos[nt] = tipos_vistos.get(nt, 0) + 1
        t = TIPOS.get(nt)
        if not t:
            continue
        d = data(r[c_base])
        if d < DESDE:
            continue
        v = data(r[c_venc])
        if v <= d:
            continue
        tx = num(r[c_tx])
        if not tx and c_tx2:
            tx = num(r[c_tx2])
        if tx is None or tx <= 0 or tx > 60:
            continue
        pos[(d, t, v)] = tx
    diag.append('tipos no arquivo: ' + json.dumps(tipos_vistos, ensure_ascii=False))
    T = sorted({(t, v) for _, t, v in pos})
    iT = {k: i for i, k in enumerate(T)}
    datas = sorted({d for d, _, _ in pos})
    R = []
    for d in datas:
        row = [None] * len(T)
        for i, (t, v) in enumerate(T):
            x = pos.get((d, t, v))
            if x is not None:
                row[i] = round(x, 4)
        R.append(row)
    # dias com poucos títulos (falha de publicação) saem
    n = [sum(x is not None for x in r) for r in R]
    mx = max(n) if n else 0
    keep = [i for i, k in enumerate(n) if k >= 0.5 * max(n[max(0, i - 20):i + 1])]
    datas = [datas[i] for i in keep]; R = [R[i] for i in keep]
    # tira colunas que nunca aparecem no período e encolhe as linhas para o fim (null no fim some)
    out = {'gen': dt.datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ'), 'fonte': 'Tesouro Transparente (Tesouro Direto), taxa de resgate da manhã',
           'T': [list(x) for x in T], 'datas': datas, 'R': R}
    json.dump(out, open(OUT, 'w'), separators=(',', ':'))
    diag += [f'títulos {len(T)}, datas {len(datas)} ({datas[0]} a {datas[-1]}), máximo por dia {mx}',
             'último dia: ' + json.dumps({f'{t} {v}': x for (t, v), x in zip(T, R[-1]) if x is not None}, ensure_ascii=False),
             f'tamanho {os.path.getsize(OUT)}']
    open('dados/curva_diag.txt', 'w').write('\n'.join(diag) + '\n')
    print('\n'.join(diag))


if __name__ == '__main__':
    main()
