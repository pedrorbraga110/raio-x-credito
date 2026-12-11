"""Exporta a base da agenda (agenda_base.json.gz + premios.json) para Excel.
Uso: python3 -I agenda_xlsx.py <agenda_base.json.gz> <premios.json> <saida.xlsx>"""
import sys, json, gzip, datetime as dt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
import unicodedata
def txt(v):
    return ILLEGAL_CHARACTERS_RE.sub(' ', unicodedata.normalize('NFKC', v)) if isinstance(v, str) else v
agf, prf, out = sys.argv[1:4]
A = json.load(gzip.open(agf, 'rt', encoding='utf-8')); P = json.load(open(prf))
S = A['series']
NAV, OURO = '1F2F44', 'F9C113'
wb = Workbook()
def sheet(ws, head, rows, fmts, larg):
    ws.append(head)
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor=NAV); c.alignment = Alignment(wrap_text=True, vertical='center')
    for r in rows: ws.append([txt(v) for v in r])
    for j, (f, w) in enumerate(zip(fmts, larg), 1):
        ws.column_dimensions[get_column_letter(j)].width = w
        if f:
            for (c,) in ws.iter_rows(min_row=2, min_col=j, max_col=j):
                c.number_format = f
    ws.freeze_panes = 'C2'; ws.auto_filter.ref = ws.dimensions
d = lambda s: dt.datetime.strptime(s, '%d/%m/%Y').date() if s else None
# Séries
ws = wb.active; ws.title = 'Séries'
rows = []
for c, s in sorted(S.items(), key=lambda x: (x[1]['emissor'], x[0])):
    p = P.get(c) or {}
    tipo = p.get('tipo') or ('Sem escritura na CVM (cia fechada?)' if s['resgate_antecipado'] else 'SND: sem resgate antecipado')
    rows.append([c, s['emissor'], s['setor'], s['emissao'], s['serie'], s['indexador'], s['remuneracao'], s['lei12431'] and 'Sim' or 'Não',
                 d(s['vencimento']), s['saldo'], s['juros'], s['amortizacao'], s['amort_cronograma'],
                 'Sim' if s['resgate_antecipado'] else 'Não', tipo, p.get('premio'), p.get('desde'), p.get('confianca'),
                 ('Sim' if p.get('oferta_resgate') else 'Não') if p else None, ('Sim' if p.get('aquisicao_facultativa') else 'Não') if p else None,
                 p.get('data_doc'), p.get('assunto'), p.get('link'), (p.get('trecho') or '')[:1500] or None, s['razao'], s['cnpj'], s['isin']])
sheet(ws, ['Código', 'Emissor', 'Setor', 'Emissão', 'Série', 'Indexador', 'Remuneração', 'Lei 12.431', 'Vencimento', 'Saldo (R$)', 'Juros',
           'Amortização', 'Cronograma de amortização', 'Resgate antecipado (SND)', 'Tipo de prêmio de resgate', 'Prêmio de resgate', 'Resgate a partir de', 'Confiança da leitura',
           'Oferta de resgate prevista', 'Aquisição facultativa (recompra)', 'Data do documento', 'Documento', 'Link CVM', 'Trecho da escritura',
           'Razão social', 'CNPJ', 'ISIN'], rows,
      [None] * 8 + ['dd/mm/yyyy', '#,##0'] + [None] * 17, [9, 24, 18, 8, 6, 9, 16, 9, 11, 16, 16, 10, 20, 11, 22, 40, 22, 18, 10, 10, 11, 30, 20, 60, 30, 16, 14])
# Eventos
ws = wb.create_sheet('Eventos')
rows = []
for data, c, ev, v, pc in A['eventos']:
    s = S[c]
    rows.append([dt.date.fromisoformat(data), c, s['emissor'], s['setor'], ev, v, (pc / 100) if pc is not None else None, s['indexador'], s['remuneracao']])
sheet(ws, ['Data', 'Código', 'Emissor', 'Setor', 'Evento', 'Principal (R$)', '% do saldo', 'Indexador', 'Remuneração'], rows,
      ['dd/mm/yyyy', None, None, None, None, '#,##0', '0.00%', None, None], [11, 9, 24, 18, 12, 16, 10, 9, 16])
# Por emissor e mês (principal)
ws = wb.create_sheet('Vencimentos por emissor')
agg = {}
for data, c, ev, v, pc in A['eventos']:
    if v is None: continue
    k = (S[c]['emissor'], data[:4]); agg[k] = agg.get(k, 0) + v
anos = sorted({k[1] for k in agg})
emis = sorted({k[0] for k in agg}, key=lambda e: -sum(v for k, v in agg.items() if k[0] == e))
rows = [[e] + [agg.get((e, a)) for a in anos] + [sum(agg.get((e, a), 0) for a in anos)] for e in emis]
sheet(ws, ['Emissor'] + anos + ['Total'], rows, [None] + ['#,##0'] * (len(anos) + 1), [26] + [13] * (len(anos) + 1))
# Notas
ws = wb.create_sheet('Notas')
for l in [
    'Base da agenda de vencimentos e eventos das debêntures (versão base, sem visão).',
    f'Calendário: {A["fonte"]}. Séries em circulação com vencimento a partir de {A["gerado"][:10]}.',
    'Datas nominais (pagamento no dia útil seguinte quando cai em dia não útil).',
    'Principal em R$ = saldo de hoje (Quantidade em Mercado x Valor Nominal Atual) distribuído pelas amortizações futuras. Juros: só a data.',
    'Amortização "variável": o SND não traz os percentuais; estimada em parcelas iguais do saldo (coluna Cronograma = estimado).',
    'Prêmio de resgate: lido das escrituras e aditamentos entregues à CVM (IPE). Só companhias abertas entregam; cias fechadas e securitizadoras ficam sem.',
    'Make-whole = o maior entre o PU par e o valor presente dos fluxos descontados à NTN-B (ou DI) +/- spread. Ao ano x prazo = prêmio % a.a. pelo prazo remanescente ou duration.',
    'Leitura automática do texto: conferir o trecho e o link antes de usar em decisão.']:
    ws.append([l])
ws.column_dimensions['A'].width = 140
wb.save(out)
print('ok', out)
