"""Converte o arquivo diário de taxas indicativas da ANBIMA (dAAmesDD.xls, uma aba por indexador)
para o formato "Dados" (23 colunas) que o build_deb.py lê.

Uso: python3 anbima_xls.py <dAAmesDD.xls> <saida.xlsx> [planilha anterior no formato Dados (xlsx)]
Campos que o arquivo diário não traz (Lei 12.431, VNA) vêm da planilha anterior,
pelo código do papel, quando houver. PU par = PU / (% PU par / 100).
"""
import sys, re, openpyxl, xlrd

TIPO = {'DI_PERCENTUAL': 'DI PERCENTUAL', 'DI_SPREAD': 'DI SPREAD', 'IPCA_SPREAD': 'IPCA SPREAD', 'PREFIXADO': 'PREFIXADO', 'IGP-M': 'IGP-M'}
H = ['Data de referência', 'Código', 'Emissor', 'Tipo Remuneração', 'Remuneração', 'Data de vencimento', 'Taxa de compra', 'Taxa de venda',
     'Taxa indicativa', 'PU Indicativo', 'Desvio padrão', 'Intervalo indicativo mínimo', 'Intervalo indicativo máximo', '% PU par', '% VNE',
     'Duration', '% Reúne', 'Referência NTN-B', 'Z-Spread', 'Spread incentivados s/ gross-up', 'Lei 12.431', 'VNA', 'PU Par']


def v(x):
    return '' if x in ('--', 'N/D', None) else x


def main(src, out, ant=None):
    A = {}
    if ant:
        R = list(openpyxl.load_workbook(ant, read_only=True)['Dados'].iter_rows(values_only=True))
        for r in R[1:]:
            d = dict(zip(R[0], r)); A[d['Código']] = d  # a última data de cada papel prevalece (arquivo em ordem de data)
    b = xlrd.open_workbook(src)
    rows = []
    for s in b.sheets():
        if s.name not in TIPO: continue
        L = [s.row_values(i) for i in range(s.nrows)]
        dref = xlrd.xldate.xldate_as_datetime(L[3][1], b.datemode).strftime('%d/%m/%Y')
        hi = next(i for i, r in enumerate(L) if r[0] == 'Código')
        for r in L[hi + 2:]:
            c = str(r[0]).strip()
            if not re.fullmatch(r'[A-Z0-9]{4,8}', c): continue
            a = A.get(c, {})
            pu, par = v(r[10]), v(r[11])
            ppar = round(pu / (par / 100), 6) if isinstance(pu, float) and isinstance(par, float) and par else a.get('PU Par', '')
            re_ = v(r[13]); re_ = f'{re_ * 100:g}%' if isinstance(re_, float) else (re_ or '--')
            rows.append([dref, c, r[1], TIPO[s.name], r[3], r[2], v(r[4]), v(r[5]), v(r[6]), pu, v(r[7]), v(r[8]), v(r[9]), par, '',
                         v(r[12]), re_, v(r[14]), '', '', a.get('Lei 12.431', ''),
                         a.get('VNA', ''), ppar])
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Dados'; ws.append(H)
    for r in rows: ws.append(r)
    wb.save(out)
    print(len(rows), 'papéis em', dref, '| com dados da planilha anterior:', sum(1 for r in rows if r[1] in A))


if __name__ == '__main__':
    main(*sys.argv[1:4])
