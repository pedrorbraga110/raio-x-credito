import csv,collections,sys
def load(path):
    L=open(path,encoding='utf-8-sig').read().splitlines()
    i=[k for k,l in enumerate(L) if l.startswith('Instrumento financeiro;')][0]
    R=list(csv.reader(L[i:],delimiter=';')); h=R[0]
    return [dict(zip(h,r)) for r in R[1:] if len(r)==len(h) and r[0]=='DEB' and r[13]!='Cancelado']
br=lambda v: float(v.replace('.','').replace(',','.')) if v not in ('','-',None) else None
def pares(N, alvo=0.02, tol=0.0015):
    """Casa as duas pontas de um negócio intermediado: mesmo papel, mesma quantidade,
    taxas a 1 bp de cada lado do meio (diferença de 2 bp). Retorna (pares, sobras)."""
    g=collections.defaultdict(list)
    for n in N: g[(n['Código IF'],n['Quantidade negociada'],n['Data negócio'])].append(n)
    P=[];S=[]
    for k,v in g.items():
        livres=list(v)
        livres.sort(key=lambda n:(br(n['Taxa negócio']) is None, br(n['Taxa negócio']) or 0))
        usado=set()
        for i,a in enumerate(livres):
            if i in usado or br(a['Taxa negócio']) is None: continue
            for j in range(i+1,len(livres)):
                if j in usado: continue
                b=livres[j]; tb=br(b['Taxa negócio'])
                if tb is None: continue
                if abs(abs(tb-br(a['Taxa negócio']))-alvo)<=tol:
                    usado|={i,j}; P.append((a,b)); break
        S+= [n for i,n in enumerate(livres) if i not in usado]
    return P,S
if __name__=='__main__':
    N=load(sys.argv[1]); P,S=pares(N)
    print(len(N),'negócios ->',len(P),'pares com 1 bp por ponta;',len(S),'descartados')
    print('volume pares (1 ponta) R$ mi', round(sum(br(a['Volume financeiro (R$)']) for a,b in P)/1e6,1), 'volume total R$ mi', round(sum(br(n['Volume financeiro (R$)']) for n in N)/1e6,1))
    for a,b in P[:8]: print(a['Código IF'],a['Quantidade negociada'],a['Taxa negócio'],b['Taxa negócio'],a['Horário negócio'],b['Horário negócio'])
