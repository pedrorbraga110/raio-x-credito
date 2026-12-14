"""Gera dados/deb_cadastro.json (cadastro público das debêntures usado por Detentores, ficha, Início e busca)
a partir da base da aba Debêntures (debentures.json, saída do build_deb.py).

Uso (na raiz do repo): python3 scripts/deb_cadastro.py /mnt/project-files/debentures/debentures.json
Papéis que saíram da base (sem quantidade em mercado no SND) continuam no cadastro com estoque 0,
para que as carteiras antigas dos fundos ainda achem o emissor.

estoque_mi: quantidade em mercado × valor nominal atualizado (SND), em R$ milhões.
estoque_mercado_mi: quantidade em mercado × PU, em R$ milhões, na mesma base de valor da carteira dos
fundos (CDA, valor de mercado). PU = mediana da marcação nos fundos na CDA mais recente; sem ela, o PU
indicativo ANBIMA; sem ele, o valor nominal. É o denominador do "% do estoque" em Detentores.
"""
import json, sys, datetime

src = sys.argv[1] if len(sys.argv) > 1 else '/mnt/project-files/debentures/debentures.json'
OUT = 'dados/deb_cadastro.json'
COLS = ['emissor', 'cnpj', 'setor', 'indexador', 'remuneracao', 'vencimento', 'estoque_mi', 'lei12431', 'taxa_anbima', 'estoque_mercado_mi', 'razao_social']
IX = {'DI SPREAD': 'DI+', 'IPCA SPREAD': 'IPCA+', 'DI PERCENTUAL': '% DI', 'PREFIXADO': 'Pré', 'IGP-M': 'Igp-M'}

def indexador(b):
    if b.get('ix') in IX:
        return IX[b['ix']]
    s = b.get('s') or {}
    ix, rem = (s.get('ix') or '').upper(), s.get('rem') or b.get('rem') or ''
    if ix.startswith('DI'):
        return '% DI' if '%' in rem.split('+')[0] and '+' not in rem else 'DI+'
    if ix.startswith('IPCA'):
        return 'IPCA+'
    if ix.startswith('PR'):
        return 'Pré'
    return ix.title() if ix else ''

d = json.load(open(src, encoding='utf-8'))
try:
    old = json.load(open(OUT, encoding='utf-8'))['d']
except Exception:
    old = {}
out, sem_pu = {}, 0
for b in d['B']:
    s = b.get('s') or {}
    qm = s.get('qm')
    est = b.get('est') if b.get('est') is not None else s.get('est')
    pf = (b.get('pf') or {}).get('pu')
    pu = pf or b.get('pu')
    if pu is None:
        sem_pu += 1
    em = (qm * pu if (qm is not None and pu) else est)
    o = old.get(b['c'])
    out[b['c']] = [b.get('n') or (o and o[0]) or '', (s.get('cnpj') or (o and o[1]) or '').zfill(14),
                   b.get('sub') or (o and o[2]) or '', (o and o[3]) or indexador(b), s.get('rem') or b.get('rem') or (o and o[4]) or '',
                   b.get('v') or (o and o[5]) or '', round(est / 1e6, 2) if est is not None else None, bool(b.get('lei')),
                   b.get('ti'), round(em / 1e6, 2) if em is not None else None, s.get('rs') or b.get('rs') or (o and len(o) > 10 and o[10]) or '']
fora = 0
for c, o in old.items():
    if c not in out:
        o = (list(o) + [None] * len(COLS))[:len(COLS)]
        o[6] = 0.0; o[9] = 0.0; o[8] = None; o[10] = o[10] or ''
        out[c] = o; fora += 1
json.dump({'fonte': f"base da aba Debêntures (SND e ANBIMA), taxas de {d['meta'].get('base', '')}; gerado em {datetime.date.today():%d/%m/%Y}",
           'cols': COLS, 'd': dict(sorted(out.items()))}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'{len(out)} papéis ({fora} fora da base, com estoque 0; {sem_pu} sem PU, estoque a mercado pelo valor nominal)')
