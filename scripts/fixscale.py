import json,gzip,statistics,sys
d=json.load(gzip.open('/home/user/data/cvm_merged.json.gz'))
F=d['F'][1:];ia=F.index('at');log=[]
for cd,v in d['c'].items():
    P=v[-1]
    ats={k:P[k][1+ia] for k in P if P[k][1+ia] and P[k][1+ia]>0}
    if len(ats)<2: continue
    med=statistics.median(ats.values())
    for k,a in ats.items():
        r=a/med
        f=1000 if 1/3000<r<1/300 else (0.001 if 300<r<3000 else None)
        if f:
            P[k]=[P[k][0]]+[x*f if isinstance(x,(int,float)) else x for x in P[k][1:]]
            log.append((cd,v[0],k,round(r,5)))
json.dump(d,gzip.open('/home/user/data/cvm_fixed.json.gz','wt'))
for l in log: print(l)
print(len(log))
