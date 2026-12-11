import json,gzip,base64,glob,sys
sys.path.insert(0,'/home/user/work')
from bio import summ
S='/home/user/site/'
def b(obj): return base64.b64encode(gzip.compress(json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode(),9)).decode()
data=json.load(open(S+'data.json')); eq=json.load(open(S+'equity.json')); no=json.load(open(S+'notas.json')); ds=json.load(open(S+'desc.json')); nm=json.load(open(S+'names.json'))
fre={}
for f in sorted(glob.glob(S+'fre/*.json')):
    for cd,v in json.load(open(f)).items():
        for a in v['adm']: a[7]=summ(a[7],a[0].title())
        v['vm']=[]
        v['vm']=[x[:6]+[x[6][:140]] for x in v['vm']]
        v['sub']=[s[:2]+[s[2][:80]]+s[3:] for s in v['sub'][:40]]
        fre[cd]=v
import os
FP=os.environ.get('FATOS','/home/user/raio-x-credito/dados/fatos.json')
fat=json.load(open(FP)) if os.path.exists(FP) else {'f':{}}
h=open('index.html').read()
blob=f'<script type="application/octet-stream" id="b-data">{b(data)}</script><script type="application/octet-stream" id="b-eq">{b(eq)}</script><script type="application/octet-stream" id="b-no">{b(no)}</script><script type="application/octet-stream" id="b-desc">{b(ds)}</script><script type="application/octet-stream" id="b-nm">{b(nm)}</script><script type="application/octet-stream" id="b-fre">{b(fre)}</script><script type="application/octet-stream" id="b-fat">{b(fat)}</script>\n'
dec="const unb=async id=>{const s=atob(document.getElementById(id).textContent.trim());const u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return JSON.parse(await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'))).text());};let FREALL=null;"
h=h.replace("let cur=null,tab='emp';let EQ={};","let cur=null,tab='emp';let EQ={};"+dec)
old_fre=h[h.index("function freOf(cd){"):h.index("function notas(){")]
h=h.replace(old_fre,"function freOf(cd){return (FREALL?Promise.resolve(FREALL):unb('b-fre').then(j=>(FREALL=j))).then(j=>j[cd]||null).catch(()=>null);}\n")
h=h.replace("function notas(){return NOTAS?Promise.resolve(NOTAS):fetch('notas.json').then(r=>r.json()).then(j=>(NOTAS=j)).catch(()=>(NOTAS={}));}","function notas(){return NOTAS?Promise.resolve(NOTAS):unb('b-no').then(j=>(NOTAS=j)).catch(()=>(NOTAS={}));}")
h=h.replace("Promise.all([fetch('data.json').then(r=>{if(!r.ok)throw 0;return r.json();}),fetch('equity.json').then(r=>r.json()).catch(()=>({})),fetch('names.json').then(r=>r.json()).then(j=>{NM=j;}).catch(()=>{})])","Promise.all([unb('b-data'),unb('b-eq').catch(()=>({})),unb('b-nm').then(j=>{NM=j;}).catch(()=>{}),unb('b-desc').then(j=>{DESC=j;}).catch(()=>{})])")
assert "fetch(" not in h.split('<script>')[-1].replace("fetch('dados/fatos.json'","")
i=h.rindex('<script>'); h=h[:i]+blob+h[i:]
open('/home/user/single/companhias.html','w').write(h)
print(len(h))
