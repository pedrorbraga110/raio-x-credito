import sys,gzip,base64
tpl,data,out=sys.argv[1:4]
pre=sys.argv[4] if len(sys.argv)>4 else ''   # prefixo dos links do Raio-X ('' no GitHub Pages)
d=base64.b64encode(gzip.compress(open(data,'rb').read(),9)).decode()
s=open(tpl).read().replace("/*DATA*/''","'"+d+"'")
s=s.replace('href="index.html','href="'+pre+'index.html')
open(out,'w').write(s)
