import sys
tpl,data,out=sys.argv[1:4]
pre=sys.argv[4] if len(sys.argv)>4 else ''   # prefixo dos links do Raio-X ('' no GitHub Pages)
d=open(data).read().replace('</','<\\/')
s=open(tpl).read().replace('/*DATA*/null',d)
s=s.replace('href="index.html','href="'+pre+'index.html').replace('href="index.html#c-${','href="'+pre+'index.html#c-${')
open(out,'w').write(s)
