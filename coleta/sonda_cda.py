"""Sonda temporária da carteira (CDA) dos fundos na CVM."""
import csv, io, zipfile, urllib.request, collections, re, os
UA={'User-Agent':'Mozilla/5.0 (raio-x-credito coleta)'}
get=lambda u: urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=600).read()
out=[];p=lambda *a: out.append(' '.join(str(x) for x in a))
idx=get('https://dados.cvm.gov.br/dados/FI/DOC/CDA/DADOS/').decode('latin-1')
fs=re.findall(r'href="(cda_fi_\d{6}\.zip)"',idx);p('arquivos',fs[-6:])
z=zipfile.ZipFile(io.BytesIO(get('https://dados.cvm.gov.br/dados/FI/DOC/CDA/DADOS/'+fs[-1])))
for n in z.namelist():
    t=z.read(n).decode('latin-1');rows=list(csv.DictReader(io.StringIO(t),delimiter=';'))
    p('##',n,len(rows));
    if not rows: continue
    p('cols',list(rows[0].keys()));p('ex',rows[0])
    for c in ['TP_FUNDO_CLASSE','TP_APLIC','TP_ATIVO','DT_COMPTC','TP_TITPUB','TP_NEGOC']:
        if c in rows[0]: p('--',c,collections.Counter(r[c] for r in rows).most_common(40))
os.makedirs('dados',exist_ok=True);open('dados/sonda_cda.txt','w').write('\n'.join(out))
