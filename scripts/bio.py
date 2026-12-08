import re
DEG=[(r'\bp[óo]s[- ]?doutor',None),(r'\bdoutor(ad[oa])?\b|\bph\.?d',"Doutorado"),(r'\bmestr(e|ado|a)\b|\bmaster\b|\bmsc\b',"Mestrado"),(r'\bmba\b',"MBA"),(r'p[óo]s[- ]gradua',"Pós")]
FIELD=r'(?:forma[çc][ãa]o(?=\s+em)|formou|gradua(?:do|da|ção)|formad[oa]|bacharel(?:ad[oa])?|licenciad[oa])\s+(?:em\s+)?(?!pel|na\b|no\b|em\b)([A-ZÁÉÍÓÚÂÊÔÃÕÇa-záéíóúâêôãõç][\wÁÉÍÓÚÂÊÔÃÕÇáéíóúâêôãõç\s]{2,40}?)(?=\s+(?:pela|pelo|pelas|na|no|em|com|e)\b|[,.(;])'
PROF=r'\b(engenheir[oa](?:\s+(?:de minas|eletricista|de computação|civil|mec[aâ]nic[oa]|el[eé]tric[oa]|de produção|químic[oa]|naval|agrônom[oa]|eletricista))?|economista|advogad[oa]|administrador[a]?(?: de empresas)?|contador[a]?|m[ée]dic[oa]|f[ií]sic[oa]|matem[aá]tic[oa])\b'
INST=r'\b(?i:pela|pelo|pelas|na|no)\s+((?:Universidade|Faculdade|Escola|Instituto|Fundação|Pontifícia|PUC|FGV|USP|UFRJ|Insper|Ibmec|Unicamp|COPPEAD|Wharton|Harvard|Stanford|Columbia|Chicago|INSEAD|IMD|London|MIT|Duke|Kellogg|Mackenzie|FAAP|IBMEC|UFMG|UFRGS|UnB|UFPE|ITA|IME|Coppead|Dom Cabral|FEA|EAESP|Poli)(?:(?!\s+e\s|\s+em\s+\d|\s+com\s|\s+-\s)[^,.;()])*(?:\s*\([A-Z][\w/-]{1,10}\))?)'
STRIP=[r'^(?:o|a)\s+(?:sr|sra|senhor|senhora)\.?\s+[^,]{2,40}?\s+(?=é|foi|possui|atua|ocupa|tem|atualmente|nos|exerce|ingressou|iniciou|est[aá]|desde|com)',
       r'^(?:sr|sra)\.?\s+[^,]{2,40}?\s+(?=é|foi|possui|atua)']
BOIL=re.compile(r'(n[ãa]o (?:esteve|est[aá]|ocupa|possui|h[aá])|pessoa exposta|condena|declar|processo administrativo|nos [úu]ltimos (?:5|cinco) anos[,:]?$)',re.I)
MON=re.compile(r'^(janeiro|fevereiro|mar[çc]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro|\d)',re.I)
SMALL={'de','do','da','dos','das','e','em','of','the','and','y'}
def abbr(i):
    i=re.sub(r'\s+(em|in)\s+\d{4}.*$','',i.strip())
    m=re.search(r'\(([A-Z][\w/-]{1,10})\)',i)
    if m: return m.group(1)
    w=[x for x in re.split(r'[\s-]+',i) if x]
    if w and len(w[-1])<2: w=w[:-1]
    if len(w)==1 and w[0].lower() in ('escola','instituto','universidade','faculdade','fundação','faculdades'): return ''
    if len(w)>=3:
        return ''.join(x[0].upper() for x in w if x.lower() not in SMALL and x[0].isalpha())
    return i
def short(s,n):
    s=s.strip(' ,;:')
    if len(s)<=n: return s
    c=s[:n].rsplit(' ',1)[0].rstrip(' ,;:(-')
    return c+'…'
def tc(s):
    s=s.strip()
    return s[0].upper()+s[1:] if s else s
def summ(bio,name=''):
    b=re.sub(r'\s+',' ',bio or '').strip()
    b=re.sub(r'\b(Sr|Sra|Dr|Dra|Srs|Ltda|Cia|Inc|Co)\.\s',r'\1 ',b)
    b=re.sub(r'\bS\.\s?A\.?',r'SA',b);b=re.sub(r'(?i)\b(empresa|cargo|per[íi]odo)\s*:\s*','',b)
    b=re.sub(r'(?:^|\.)\s*-\s*',r'. ',b).strip('. ')
    b=re.sub(r'(?i)(forma[çc][ãa]o acad[êe]mica|experi[êe]ncia profissional|principais experi[êe]ncias[^:]*)\s*:\s*','',b)
    if not b: return ['','']
    low=b.lower()
    # formação
    f=None
    m=re.search(FIELD,b,re.I)
    if m and not MON.match(m.group(1)): f=tc(m.group(1).strip())
    else:
        m=re.search(PROF,b,re.I)
        if m: f=tc(m.group(1))
    inst=re.search(INST,b)
    degs=[]
    for r,t in DEG:
        if t and re.search(r,low) and t not in degs: degs.append(t)
    if 'Doutorado' in degs or 'Mestrado' in degs or 'MBA' in degs:
        degs=[d for d in degs if d!='Pós']
    form=''
    ia=abbr(inst.group(1)) if inst and inst.end()<len(b)-2 else ''
    if f: form=f+(f' ({ia})' if ia else '')
    elif ia: form=ia
    if degs: form=(form+' · ' if form else '')+', '.join(degs)
    # experiência: frases que não são formação nem boilerplate
    sents=re.split(r'(?<=[\w\)])\.\s*(?=[A-ZÁÉÍÓÚ])',b)
    exp=''
    for s in sents:
        t=s
        for r in STRIP: t=re.sub(r,'',t,flags=re.I)
        t=re.sub(r'^(?i:o|a)\s+(?i:sr|sra|dr|dra)\.?\s*(?:[A-ZÁÉÍÓÚÂÊÔÃÕ][\w.]*\s+){1,6}','',t)
        if name:
            nt={w.lower() for w in name.split() if len(w)>2}
            w=t.split(' ')
            k=0
            while k<len(w)-1 and w[k].strip(',').lower() in nt: k+=1
            if k: t=' '.join(w[k:]).lstrip(', ')
        t=re.sub(r'^(?:também conhecid[oa] como [^,]+,\s*)','',t)
        t=re.sub(r'^(?i:ele|ela)\s+','',t)
        t=re.sub(r'^(?:é|foi)\s+','',t)
        if re.match(r'(?i)(natural de|nascid|nosso |nossa |membro (?:efetivo |suplente )?do conselho de administração da companhia)',t): continue
        if name:
            for k in range(len(name.split()),0,-1):
                pre=' '.join(name.split()[:k])
                if t.lower().startswith(pre.lower()+' '): t=t[len(pre)+1:];break
        if BOIL.search(t): continue
        if re.match(r'(?:é\s+|também\s+(?:é\s+)?|se\s+)?(?:forma[çc][ãa]o em|formou|estudou|doutor|conclu|advogad[oa],?\s+(?:formad|gradua|p[óo]s|doutor|mestr)|gradua|formad|bacharel|licenciad|p[óo]s|possui (?:mba|mestrado|gradua|forma)|mba|mestr|engenheir|economista|advogad|administrador|contador)',t,re.I) and True:
            # frase de formação; tenta o resto após ';' ou ' e atua'
            mm=re.search(r'(?:,|;| e)\s+((?:atua|atuou|foi|é|possui (?:ampla|larga|vasta|mais|experi)|com \d|tem|trabalh|ocup|exerc)[^.]*)',t,re.I)
            mm=mm or re.search(r'(?:,|;)\s+((?:s[óo]ci[oa]|diretor|membro|ceo|cfo|presidente|conselheir|fundador)[^.]*)',t,re.I)
            if mm: exp=mm.group(1);break
            continue
        exp=t;break
    if not exp and not form: exp=b
    exp=exp.strip(' ,;:-')
    exp=re.sub(r'^(?:é|foi)\s+','',exp.strip())
    exp=tc(re.sub(r'^(?:atualmente,?\s*)','',exp,flags=re.I))
    if len(b)>=200 and exp and b.endswith(exp[-12:]):
        k=max(exp.rfind(', '),exp.rfind('; '))
        exp=exp[:k]+'…' if k>50 else exp.rsplit(' ',1)[0].rstrip(' ,;:(-')+'…'
    exp=re.sub(r'\b(?:nosso|nossa)\s+','',exp)
    if len(exp.rstrip('…'))<28: exp=''
    if len(exp)>130:
        cut=exp[:130]; k=max(cut.rfind(', '),cut.rfind('; '),cut.rfind(' e '))
        exp=exp[:k]+'…' if k>70 else short(exp,125)
    return [short(form,60),exp.rstrip('.')]
if __name__=='__main__':
    import json,glob,random
    random.seed(3)
    L=[]
    for p in glob.glob('/home/user/site/fre/*.json'):
        for cd,f in json.load(open(p)).items(): L+= [a[7] for a in f['adm']]
    for x in random.sample(L,25):
        print('>',x[:220]); r=summ(x); print('  F:',r[0]); print('  E:',r[1])
