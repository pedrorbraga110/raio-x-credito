import json,sys
B=json.load(open('/home/user/data/b3det.json')); W=json.load(open('/home/user/data/wiki.json'))
try: X=json.load(open('/home/user/data/xp.json'))
except Exception: X={}
E=json.load(open('/home/user/site/equity.json'))
D={}
for cd in set(B)|set(W)|set(E):
    o={}
    if cd in B: o['b']=B[cd]
    if cd in W: o['w']=[W[cd][1],W[cd][2]]
    tk=E.get(cd,{}).get('t',[[None]])[0][0] if cd in E else None
    if tk and tk in X: o['x']=X[tk]+[tk]
    D[cd]=o
json.dump(D,open('/home/user/site/desc.json','w'),ensure_ascii=False,separators=(',',':'))
print(len(D),sum('x' in v for v in D.values()))
