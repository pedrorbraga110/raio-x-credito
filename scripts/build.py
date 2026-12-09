import json,sys,gzip,hashlib
src=sys.argv[1]; out=sys.argv[2]
raw=open(src,'rb').read()
if raw[:2]==b'\x1f\x8b': raw=gzip.decompress(raw)
d=json.loads(raw)
F=d['F'][1:]
FLOW=set('rec cpv lb ebit da rf rfr rfd lair ir ll fco fci fcf vc capex jp div capt amort arrp rsac'.split())
BS=[f for f in F if f not in FLOW]
MES='jan fev mar abr mai jun jul ago set out nov dez'.split()
def lab(fim): return MES[int(fim[5:7])-1]+'/'+fim[2:4]
FIN=('banc','financ','segur','previd','capitaliz','intermed','bolsa','arrendamento mercantil','crédito','securitiz','factoring')
comps=[]
for cd,v in d['c'].items():
    name,cnpj,srcst,setor,sit,cat,merc,ctrl,aud,sitem,P=v
    A=sorted([k for k in P if k[0]=='A'], key=lambda k:k[2:])
    Q=sorted([k for k in P if k[0]=='Q'], key=lambda k:k[2:])
    per=[]
    def vals(k): return dict(zip(F,P[k][1:]))
    for k in A:
        x=vals(k); fim=k[2:]; ini=P[k][0]
        fy=fim[:4] if fim[5:7]=='12' else 'FY'+ini[2:4]
        per.append({'l':fy if fim[5:7]=='12' else f'{fy} ({lab(fim)})','t':'A','f':fim,'v':x})
    if Q:
        q=vals(Q[-1]); fimq=Q[-1][2:]
        ltm=None
        if len(Q)==2 and A:
            a=vals(A[-1]); p=vals(Q[0])
            if P[Q[-1]][0]>A[-1][2:]:
                ltm={}
                for f in F:
                    if f in FLOW:
                        if a.get(f) is None or q.get(f) is None or p.get(f) is None:
                            ltm[f]=None
                        else: ltm[f]=a[f]+q[f]-p[f]
                    else: ltm[f]=q.get(f)
        if ltm: per.append({'l':'LTM '+lab(fimq),'t':'L','f':fimq,'v':ltm})
        else:
            per.append({'l':'Acum. '+lab(fimq),'t':'Q','f':fimq,'v':q})
    if not per: continue
    s=(setor or '').lower()
    fin= any(w in s for w in FIN) or (per[-1]['v'].get('cpv') is None and per[-1]['v'].get('rec') not in (None,0) and (per[-1]['v'].get('lb') is None))
    # compact: values in R$ mil -> mn, 1 decimal
    cols=[]
    for p in per:
        cols.append([p['l'],p['t'],p['f']]+[None if p['v'].get(f) is None else round(p['v'][f]/1000,1) for f in F])
    comps.append([cd,name,cnpj,setor,sit,cat,merc,ctrl,aud,sitem,srcst,1 if fin else 0,cols])
res={'F':F,'gen':d.get('gen'),'c':comps}
open(out,'w').write(json.dumps(res,ensure_ascii=False,separators=(',',':')))
print(len(comps), sum(c[11] for c in comps))
