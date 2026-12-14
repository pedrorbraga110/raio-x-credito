"""Reserva dos indicadores do Banco Central para o Início e o Mercado: dados/bcb.json.

As páginas leem Selic, CDI, IPCA 12 meses e PTAX direto da API do BC no navegador. Quando a API não
responde, usam esta cópia, gravada pelo workflow curva.yml (dias úteis, 08h15 e 18h30).
Formato igual ao das APIs: sgs{série: [{data, valor}]} e ptax [itens do OData CotacaoMoedaPeriodo].
"""
import json, datetime, urllib.request, sys

UA = {'User-Agent': 'CreditDash/1.0 (dados publicos)'}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.loads(r.read().decode('utf-8'))

hoje = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=3)).date()  # Brasília
out = {'gen': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'sgs': {}, 'ptax': []}
try:
    out.update({k: v for k, v in json.load(open('dados/bcb.json')).items() if k in ('sgs', 'ptax')})
except Exception:
    pass
ok = 0
for n, dias in ((432, 60), (4389, 40), (13522, 400)):
    try:
        # por período (o 'ultimos/N' aceita no máximo 20 e, na Selic meta, devolve datas futuras)
        ini, fim = (hoje - datetime.timedelta(days=dias)).strftime('%d/%m/%Y'), hoje.strftime('%d/%m/%Y')
        L = get(f'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{n}/dados?formato=json&dataInicial={ini}&dataFinal={fim}')
        if isinstance(L, list) and L:
            # a API pode vir em ordem decrescente e, na Selic meta, com datas futuras (até a próxima reunião do Copom)
            dt = lambda x: datetime.datetime.strptime(x['data'], '%d/%m/%Y').date()
            L = sorted((x for x in L if dt(x) <= hoje), key=dt)
            if L:
                out['sgs'][str(n)] = L[-20:]; ok += 1
    except Exception as e:
        print('SGS', n, e, file=sys.stderr)
f = lambda d: d.strftime('%m-%d-%Y')
try:
    u = ("https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaPeriodo(moeda=@moeda,dataInicial=@dataInicial,dataFinalCotacao=@dataFinalCotacao)"
         f"?@moeda='USD'&@dataInicial='{f(hoje - datetime.timedelta(days=15))}'&@dataFinalCotacao='{f(hoje)}'&$format=json")
    V = get(u)['value']
    if V:
        out['ptax'] = V; ok += 1
except Exception as e:
    print('PTAX', e, file=sys.stderr)
print('séries atualizadas:', ok, 'de 4')
if ok:
    json.dump(out, open('dados/bcb.json', 'w'), ensure_ascii=False, separators=(',', ':'))
else:
    sys.exit(1)
