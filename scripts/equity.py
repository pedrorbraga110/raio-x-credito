import json
D='/tmp/claude-tool-results/2960b38f-8f94-5187-8a12-b74dcb95e597/'
s=json.load(open(D+'mcp-remote-devices-Claude_Browser__javascript_tool-1796754152909-1mklq5-f9a244ca.txt'))[0]['text']
s,_=json.JSONDecoder().raw_decode(s); S=json.loads(s[3:s.rindex('END')])
raw=json.load(open('data/equity_raw.json')); raw['shr']=S; json.dump(raw,open('data/equity_raw.json','w'))
d=json.load(open('work/data.json'))
root={}
for cd,r,cnpj,seg,mk in raw['b3']: root.setdefault(cd,(r,seg,mk))
bytk={}
for t in raw['cot']: bytk.setdefault(t[0][:4],[]).append(t)
EQ={}
for c in d['c']:
    cd,cnpj=c[0],c[2]
    if cd not in root: continue
    r,seg,mk=root[cd]
    tks=[t for t in bytk.get(r,[]) if len(t[0]) in (5,6)]
    if not tks: continue
    px={}
    for t in tks:
        cls='ON' if t[1].startswith('ON') else 'PN' if t[1].startswith('PN') else 'UNT' if t[1].startswith('UNT') else t[1][:3]
        if cls not in px or t[10]>px[cls][10]: px[cls]=t
    sh=S.get(cnpj)
    mcap=None
    if sh:
        _,on,pn,tot,ton,tpn,ttot=sh
        pon=px.get('ON',[None]*5)[4]; ppn=px.get('PN',[None]*5)[4]
        if on or pn:
            a=(on-ton)*(pon or ppn or 0)+(pn-tpn)*(ppn or pon or 0)
            mcap=a/1e6 if a else None
        elif tot and (pon or ppn): mcap=(tot-ttot)*(pon or ppn)/1e6
    F=d['F'];last=c[12][-1];pl=last[3+F.index('pl')]
    scale=1
    if mcap and pl and pl>0 and mcap/pl<0.02 and 0.02<mcap*1000/pl<100: scale=1000; mcap*=1000
    tl=sorted(tks,key=lambda t:-t[10])
    EQ[cd]={'r':r,'seg':seg,'mk':mk,'mcap':mcap,'sh':[x*scale for x in sh[1:]] if sh else None,'shd':sh[0][:10] if sh else None,
            't':[[t[0],t[1],t[3],t[4],t[5],t[6],t[7],t[8],t[9],t[10],t[11],t[12]] for t in tl]}
json.dump(EQ,open('site/equity.json','w'),ensure_ascii=False,separators=(',',':'))
print(len(EQ)); print(EQ.get('024228',{}).get('mcap'), EQ['024228']['sh'], EQ['024228']['t'][0][:11])
import os;print(os.path.getsize('site/equity.json'))
for k in ['009512','004170','020575']: print(k,EQ.get(k,{}).get('mcap'))
