"""Sonda temporária: cabeçalhos e valores do cadastro e do informe diário de fundos da CVM."""
import csv, io, zipfile, urllib.request, collections, datetime, os
UA={'User-Agent':'Mozilla/5.0 (raio-x-credito coleta)'}
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=300).read()
out=[]
p=lambda *a: out.append(' '.join(str(x) for x in a))
z=zipfile.ZipFile(io.BytesIO(get('https://dados.cvm.gov.br/dados/FI/CAD/DADOS/registro_fundo_classe.zip')))
for n in z.namelist():
    t=z.read(n).decode('latin-1'); rows=list(csv.DictReader(io.StringIO(t),delimiter=';'))
    p('##',n,len(rows)); p('cols',list(rows[0].keys())); p('ex',rows[0])
    for c in ['Tipo_Fundo','Tipo_Classe','Classificacao','Classificacao_Anbima','Situacao','Tributacao_Longo_Prazo','Publico_Alvo','Exclusivo','Forma_Condominio','Indicador_Desempenho','Entidade_Investimento']:
        if c in rows[0]:
            p('--',c,collections.Counter(r[c] for r in rows).most_common(60))
    if 'Classificacao_Anbima' in rows[0]:
        for r in rows[:0]: pass
    nm=[k for k in rows[0] if 'Denomina' in k]
    if nm:
        for kw in ['INCENTIVAD','INFRA','12.431','CRÉDITO PRIVADO','CREDITO PRIVADO','DEBENTURE','DEBÊNTURE']:
            hits=[r for r in rows if kw in r[nm[0]].upper()]
            p('kw',kw,len(hits),[ (r[nm[0]],r.get('Classificacao_Anbima'),r.get('Situacao')) for r in hits[:8]])
d=datetime.date.today()
for m in [d.replace(day=1)-datetime.timedelta(days=1), d]:
    u=f'https://dados.cvm.gov.br/dados/FI/DOC/INF_DIARIO/DADOS/inf_diario_fi_{m:%Y%m}.zip'
    try:
        z=zipfile.ZipFile(io.BytesIO(get(u)))
        for n in z.namelist():
            t=z.read(n).decode('latin-1').splitlines()
            p('##',u,n,len(t)); p('\n'.join(t[:4])); p('last',t[-1])
    except Exception as e: p('ERR',u,e)
try:
    t=get('https://dados.cvm.gov.br/dados/FI/DOC/INF_DIARIO/DADOS/').decode('latin-1')
    import re; p('index tail', re.findall(r'href="([^"]+)"',t)[-6:])
except Exception as e: p('ERR idx',e)
os.makedirs('dados',exist_ok=True)
open('dados/sonda_fundos.txt','w').write('\n'.join(out))
