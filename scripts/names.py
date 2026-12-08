import json,re,collections
S='/home/user/site/'
d=json.load(open(S+'data.json'))
OV={'009512':'Petrobras','019348':'Itaú Unibanco','001023':'Banco do Brasil','000906':'Bradesco','020532':'Santander Brasil','025372':'Assaí','008656':'Metalúrgica Gerdau','003980':'Gerdau',
'017671':'Vivo (Telefônica Brasil)','024821':"Rede D'Or",'023531':'Claro','009067':'Suzano Holding','013986':'Suzano','005258':'RD Saúde (Raia Drogasil)','002453':'Cemig','004030':'CSN','014443':'Sabesp',
'024392':'Hapvida','020303':'Cemig Distribuição','020320':'Cemig GT','027189':'Votorantim Cimentos','006505':'Casas Bahia','022616':'BTG Pactual','080225':'Grupo Éxito','014311':'Copel','027090':'TIM Brasil',
'024929':'TIM','080209':'Nubank (Nu Holdings)','014320':'Usiminas','028126':'Banco BV','024783':'Natura &Co','019550':'Natura','001210':'Banrisul','014176':'Enel São Paulo','019569':'Gol','024112':'Azul',
'012653':'Klabin','023396':'Aegea','021121':'SulAmérica','026808':'Copel Distribuição','024740':'Copel GeT','018821':'Motiva','019763':'EDP Brasil','014524':'Neoenergia Coelba','025950':'3tentos','025712':'GPS',
'014826':'GPA (Pão de Açúcar)','003824':'CPFL Paulista','019275':'CPFL Piratininga','008133':'Renner','019879':'Light','008036':'Light SESA','023000':'Light Energia','011932':'Iochpe-Maxion','080217':'Inter&Co','057886':'Inter&Co (BDR)',
'025127':'Compass','020796':'Daycoval','017329':'Engie Brasil','025410':'SBF Comércio (Centauro)','024694':'Grupo SBF','027014':'Solar Coca-Cola','020346':'Profarma','014109':'Randoncorp','021199':'Banco Pan',
'026700':'Eurofarma','016527':'RGE','025682':'Viveo','024813':'Localiza Fleet','019739':'Localiza','004669':'Riachuelo (Guararapes)','018376':'ISA Energia','020338':'M. Dias Branco','003050':'Enel Rio',
'017485':'Neoenergia Elektro','014460':'Cyrela','020745':'SLC Agrícola','021733':'Cielo','026530':'Cencosud Brasil','001325':'Banco Mercantil','014869':'Enel Ceará','015636':'Comgás','024600':'Banco BMG',
'025984':'CBA','014362':'Neoenergia Pernambuco','018139':'Neoenergia Cosern','027618':'Porto Saúde','019623':'Dasa','028045':'VLI','021431':'Hypera','019445':'Copasa','014206':'BRB','007617':'Itaúsa',
'024260':'Smart Fit','024848':'C&A','017973':'Cogna','016748':'Corsan','018627':'Sanepar','017949':'MRS Logística','080187':'Aura Minerals','024708':'NTS','027200':'PetroRio Jaguar','020516':'São Martinho',
'027103':'CTG Brasil','027111':'XP Investimentos','009989':'Refit (Manguinhos)','020648':'CEEE Equatorial','025100':'Cury','016985':'EDP São Paulo','015342':'EDP Espírito Santo','024961':'Ambipar','024716':'Vamos',
'022810':'Eldorado Brasil','027766':'Petz Cobasi','016772':'BNDESPAR','024317':'Zamp (Burger King)','027022':'V.tal','019771':'Arteris','021016':'Yduqs','006211':'Frasle Mobility','008575':'Mahle Metal Leve',
'021490':'Alupar','024830':'BRK Ambiental','026123':'Oncoclínicas','010456':'Alpargatas','021148':'Tenda','005576':'Energisa MS','014605':'Energisa MT','021350':'Direcional','025658':'AgroGalaxy','025453':'Intelbras',
'016616':'Naturgy CEG','020605':'JHSF','024180':'IRB(Re)','023248':'Ânima','023515':'GRU Airport','018775':'Invepar','017892':'Santos Brasil','020257':'Taesa','020192':'AutoBAn','011762':'Vulcabras',
'020982':'Multiplan','027820':'Salta','024805':'Vivara','026301':'Unigel','015369':'FCA (Ferrovia Centro-Atlântica)','020710':'Log-In','025780':'PetroReconcavo','022357':'Allos','021032':'Algar Telecom',
'025526':'Cruzeiro do Sul Educacional','025038':'Quero-Quero','026247':'Wilson Sons','027065':'Metrô SP','011312':'Oi','013773':'Portobello (PBG)','019615':'Grendene','020613':'Metalfrio','025690':'Mater Dei',
'023221':'Ser Educacional','022675':'Hidrovias do Brasil','016861':'Casan','003069':'Ferbasa','024953':'Estapar','020397':'Ecovias Imigrantes','002577':'CESP','025542':'Le Biscuit (CVLB)','019909':'brMalls',
'023574':'IMC','027731':'ViaQuatro (Linha 4)','016241':'Sanasa','008672':'Iguatemi S.A.','020494':'Iguatemi Shopping Centers','006173':'Taurus','024910':'Locaweb (LWSA)','023310':'CVC','022055':'Marisa',
'023507':'Ourofino','022365':'Enauta','022144':'MetrôRio','020770':'EZTec','080233':'JBS N.V.','020575':'JBS S.A.','025917':'Raízen','023230':'Raízen Energia','027740':'PRIO Forte','022187':'PRIO',
'024171':'Carrefour Brasil (Atacadão)','004820':'Braskem','023264':'Ambev','028142':'J&F','024295':'Vibra','018465':'Ultrapar','020788':'Marfrig','016292':'BRF','020931':'Minerva','020010':'Equatorial',
'015539':'Neoenergia','025003':'Simpar','020087':'Embraer','018660':'CPFL Energia','002437':'Axia','027472':'Axia Norte','003328':'Axia Nordeste','027480':'Axia Sul','023388':'Axia UHE Santo Antônio',
'016659':'Porto','005410':'WEG','019836':'Cosan','025186':'Grupo Mateus','022470':'Magalu','015253':'Energisa','025585':'CSN Mineração','004170':'Vale','023825':'Movida','025828':'Movida Locação',
'017450':'Rumo','026620':'Auren','025640':'Auren Participações','026174':'Auren Operações','020990':'Americanas','025577':'Equatorial Goiás','018309':'Equatorial Pará','016608':'Equatorial Maranhão',
'025291':'Brava Energia','019453':'EcoRodovias','021903':'EcoRodovias Concessões','002461':'Celesc','020915':'MRV','021610':'B3','022349':'Azzas 2154','024228':'Camil','001228':'Banco do Nordeste',
'021881':'Fleury','008451':'Marcopolo','021091':'Dexco','026190':'Caramuru','015300':'Rumo Malha Norte','017930':'Rumo Malha Paulista','015709':'Rumo Malha Sul','026484':'Rumo Malha Central','017850':'Rumo Malha Oeste',
'023280':'Unidas Locações','027162':'Unidas Locadora','026441':'Serena','023426':'Serena Geração','020028':'Valid','019992':'Totvs','000922':'Banco da Amazônia','025097':'Norte Energia','020567':'Banco Pine',
'001155':'Banestes','020958':'ABC Brasil','025801':'Rodobens','026280':'Comerc','026760':'Tecidos e Armarinhos Miguel Bartolomeu','025011':'Grupo Soma','026743':'Águas do Rio 4','026735':'Águas do Rio 1',
'011592':'Unipar','018953':'CPFL Geração','027782':'Rodoanel Norte','021156':'J. Macêdo','025992':'InterCement','001384':'Banco Alfa','021555':'Locamérica','016373':'Cedae','005770':'Eucatex','025496':'Jalles Machado',
'027839':'CPX Distribuidora','021237':'Eneva','025704':'Boa Safra','019640':'Bradesco Leasing','025534':'OceanPact','025879':'Kora Saúde','027456':'EcoRioMinas','003204':'CPFL Transmissão','025550':'Orizon',
'027219':'Granja Faria','020621':'Heringer','018996':'Energisa Sergipe','023620':'CBO','021709':'Cia Mineira de Açúcar e Álcool','021466':'Banco RCI','025631':'Kalunga','027723':'EPR Litoral Pioneiro','027715':'EPR Infraestrutura PR',
'026379':'Madero','026069':'Armac','024090':'Hermes Pardini','003891':'Financeira Alfa','024824':'','028118':'Brasil Terrenos','025771':'Hospital Care','020028':'Valid','025178':'Gasmig','021814':'Ferrovia Norte Sul',
'000094':'Panatlântica','026875':'Eixo SP','025500':'Bemobi','001120':'Banese','025062':'Lavvi','022012':'Mills','027227':'Origem Energia','014664':'Schulz','012190':'Bombril','024236':'Priner','027693':'Brisanet',
'027340':'Metrocasa','024627':'Blau','026727':'Iguá Rio de Janeiro','016632':'Dexxos','013285':'Josapar','002429':'Irani','026425':'Aço Verde do Brasil','026956':'Oceânica','026409':'Vero','028002':'Brasil Educação',
'027502':'Giga+ Fibra','026506':'Lupo','023175':'Iguá Saneamento','020362':'Positivo','025070':'Plano&Plano','025429':'Nissei','018546':'Cagece','027251':'Inspirali','026166':'Oba Hortifruti','026301':'Unigel',
'015369':'FCA','025674':'HMobi','026050':'Unifique','023442':'Águas Guariroba','024660':'BBM Logística','022497':'Qualicorp','021440':'Veste','026026':'Desktop','023833':'Way-306 (CRSM)','022071':'Rota das Bandeiras',
'024341':'Entrevias','024880':'LM Frotas','027073':'Solví Essencis','025348':'Elfa','025046':'d1000 Varejo Farma','027430':'Alubar','027510':'Vital Engenharia Ambiental','020800':'Tegma','025143':'Pacaembu',
'024864':'Energisa Sul-Sudeste','003271':'Energisa Minas Rio','021938':'Energisa Paraíba','014869':'Enel Ceará','026182':'Teuto','025755':'Banco Modal','024013':'',
'022020':'JSL','021202':'Vix Logística','025330':'Allied','027499':'Brasil Tecnologia','024394':'','023167':'Rodovias das Colinas','023922':'Rota do Oeste','025623':'Rio Paraná Energia','026522':'Cerradinho Bio',
'023515':'GRU Airport','014109':'Randoncorp','021067':'Moura Dubeux','026980':'Vipal','025780':'PetroReconcavo','022845':'Biosev','014346':'Whirlpool','010456':'Alpargatas','009342':'Dimed (Panvel)',
'022608':'Pague Menos','027529':'Fisia','025089':'Pet Center (Petz)','027707':'Automob Participações','027413':'Automob','003190':'Rede Energia','027642':'Equipav Saneamento','027774':'BTG Pactual Commodities',
'027553':'Engelhart CTP','025712':'GPS','080020':'GP Investments','080195':'G2D Investments','080152':'PPLA','020001':'XX de Novembro Investimentos','027685':'R/Holdings','018708':'Cia. de Participações Aliança da Bahia','019186':'Saneago','026247':'Wilson Sons','027308':'Refinaria de Manaus (Ream)',
}
OV={k:v for k,v in OV.items() if v}
ACR={'SA','S/A','LTDA','CIA','BCO','PART','EMPREEND','PARTICIPACOES','PARTICIPAÇÕES','HOLDING','INC','LTD','N.V.','CO'}
UP={'BR','B3','BTG','BRF','JBS','WEG','CSN','TIM','CPFL','EDP','MRV','JSL','IRB','BRB','CVC','IMC','ISA','BNDES','XP','ABC','BMG','RCI','SBF','GPS','NTS','CEG','CBA','SLC','JHSF','TCP','CBO','SPE','UHE','PCH','PCHS','BBM','LM','TPI','EPR','GSH','OZN','ATT','AES','CEB','CTC','LPS','MPM','BRZ','HBR','RNI','FGR','INC','EZ','RJ','SP','MG','PR','RS','SC','BA','PE','CE','DF','GO','ES','MT','MS','PA','AM','II','III','IV','VI','VII','BR-040','MG-050','BR163','SA','T4F','CSU','DM','CS','LWSA','IGB','NCF','MGI','MNLT','BTGI','WTC','K-INFRA','RDVC','CCX','CEEE-D','CEEE','CELG','CELGPAR','EMAE','OSX','PDG','DTCOM','LAMSA','FTL','CLI','GP','G2D','PPLA','BRBI','LG','BL','IPO'}
SMALL={'de','da','do','das','dos','e','em','para','a','o'}
ACC={'SAO':'SÃO','PARTICIPACOES':'PARTICIPAÇÕES','ENERGETICA':'ENERGÉTICA','AGUA':'ÁGUA','AGUAS':'ÁGUAS','GAS':'GÁS','SAUDE':'SAÚDE','LOGISTICA':'LOGÍSTICA','PETROLEO':'PETRÓLEO','PETROLEOS':'PETRÓLEOS','COMERCIO':'COMÉRCIO',
 'INDUSTRIA':'INDÚSTRIA','ALIMENTACAO':'ALIMENTAÇÃO','EDUCACAO':'EDUCAÇÃO','SERVICOS':'SERVIÇOS','DISTRIBUICAO':'DISTRIBUIÇÃO','GERACAO':'GERAÇÃO','TRANSMISSAO':'TRANSMISSÃO','ELETRICA':'ELÉTRICA','METALURGICA':'METALÚRGICA',
 'SIDERURGICA':'SIDERÚRGICA','AGRICOLA':'AGRÍCOLA','PARANA':'PARANÁ','MARANHAO':'MARANHÃO','CEARA':'CEARÁ','GOIAS':'GOIÁS','BRASILIA':'BRASÍLIA','AMAZONIA':'AMAZÔNIA','CONCESSOES':'CONCESSÕES','LOCACAO':'LOCAÇÃO',
 'LOCACOES':'LOCAÇÕES','VEICULOS':'VEÍCULOS','MAQUINAS':'MÁQUINAS','ELETRONICA':'ELETRÔNICA','TECNOLOGICA':'TECNOLÓGICA','TEXTIL':'TÊXTIL','CONFECCOES':'CONFECÇÕES','INDUSTRIAS':'INDÚSTRIAS','MECANICAS':'MECÂNICAS',
 'COMPANHIA':'COMPANHIA','ACUCAR':'AÇÚCAR','ALCOOL':'ÁLCOOL','TERESOPOLIS':'TERESÓPOLIS','IMOBILIARIOS':'IMOBILIÁRIOS','IMOBILIARIA':'IMOBILIÁRIA','ECONOMICO':'ECONÔMICO','HIDRELETRICA':'HIDRELÉTRICA','TERMELETRICA':'TERMELÉTRICA',
 'FABRICA':'FÁBRICA','HOTEIS':'HOTÉIS','SOLUCOES':'SOLUÇÕES','INFORMATICA':'INFORMÁTICA','MINERACAO':'MINERAÇÃO','JUDICIAL':'JUDICIAL','FIACAO':'FIAÇÃO','LIQUIDACAO':'LIQUIDAÇÃO','SECURITIZACAO':'SECURITIZAÇÃO','CREDITO':'CRÉDITO','CREDITOS':'CRÉDITOS','VIARIO':'VIÁRIO','PUBLICOS':'PÚBLICOS','TECNOLOGIA':'TECNOLOGIA','INVESTIMENTOS':'INVESTIMENTOS','ADMINISTRACAO':'ADMINISTRAÇÃO','CONSTRUCOES':'CONSTRUÇÕES','INFORMACOES':'INFORMAÇÕES','COMUNICACAO':'COMUNICAÇÃO','TELECOMUNICACOES':'TELECOMUNICAÇÕES','EXPORTACAO':'EXPORTAÇÃO','IMPORTACAO':'IMPORTAÇÃO','MUNICOES':'MUNIÇÕES','OPERACOES':'OPERAÇÕES','NAVEGACAO':'NAVEGAÇÃO','PRODUCAO':'PRODUÇÃO','SANEAMENTO':'SANEAMENTO','INCORPORACOES':'INCORPORAÇÕES','PROPRIEDADES':'PROPRIEDADES'}
def clean(rs):
    s=rs.strip()
    s=re.sub(r'\s*-?\s*EM RECUPERA[ÇC][ÃA]O JUDICIA\w*','',s,flags=re.I)
    s=re.sub(r'\s*-?\s*EM LIQUIDA[ÇC][ÃA]O.*$','',s,flags=re.I)
    m=re.search(r'\s-\s*([A-ZÀ-Ü0-9][A-ZÀ-Ü0-9 \-]{1,14})$',s)  # sufixo de marca: "CIA ... - COPEL"
    if m and len(m.group(1).split())<=2 and not re.search(r'S\.?A\.?$|LTDA',m.group(1)): return tc(m.group(1),True)
    m=re.match(r'^(.*?)\bS\.?\s?A\.?\s*-?\s*([A-ZÀ-Ü]{4,})$',s)  # "... S.A. PETROBRAS", "S.A.-ECOPISTAS"
    if m: return tc(m.group(2),True)
    m=re.match(r'^([A-ZÀ-Ü0-9&+]+(?:\s[A-ZÀ-Ü0-9&+]+)?)(?:\s+S\.?/?A\.?)?\s+-\s+(.+)$',s)  # "BRASILAGRO - CIA BRAS ..."
    if m and len(m.group(2).split())>=2: return tc(m.group(1),True)
    s=re.sub(r'[\s,-]*\b(S\.?\s?/?\s?A\.?|S/A|SA|LTDA\.?|INC\.?|LTD\.?|N\.V\.)\s*$','',s,flags=re.I).strip(' ,-.')
    s=re.sub(r'^BCO\b','BANCO',s); s=re.sub(r'^CIA\b','CIA',s); s=re.sub(r'^CONC\b','CONCESSIONÁRIA',s)
    s=re.sub(r'\s+EMPREEND(IMENTOS|\.)?\s+E\s+PARTICIPA\w*$','',s,flags=re.I)
    s2=re.sub(r'\s+(PARTICIPA[ÇC](Õ|O)ES|PARTICIP\.?|PART\.?)(\s+E\s+\w+)?$|\s+HOLDING$','',s,flags=re.I).strip()
    if len(s2)>=3: s=s2
    s=re.sub(r'\s*-\s*$','',s)
    return tc(s)
def tc(s,brand=False):
    out=[]
    for i,w in enumerate(re.split(r'(\s+)',s)):
        if not w.strip(): out.append(w);continue
        W=ACC.get(w.upper().strip('.,'),w.upper())
        if w.upper() in UP or (brand and len(w)<=4 and w.isupper()) or re.fullmatch(r'[A-Z]\.?(&[A-Z]\.?)+|[A-Z]{1,3}\d+|\d+\w*',w): out.append(w.upper());continue
        lw=W.lower()
        if i>0 and lw in SMALL: out.append(lw);continue
        out.append('-'.join(p[:1].upper()+p[1:] for p in lw.split('-')))
    r=''.join(out)
    r=re.sub(r"D'or","D'Or",r); r=r.replace('Cia ','Cia. ')
    return r
names={}
for x in d['c']:
    names[x[0]]=OV.get(x[0]) or clean(x[1])
# colisões: volta para a razão social limpa sem cortar "Participações"
cnt=collections.Counter(names.values())
for x in d['c']:
    if cnt[names[x[0]]]>1 and x[0] not in OV: names[x[0]]=tc(re.sub(r'\s*-?\s*EM RECUPERA[ÇC][ÃA]O JUDICIA\w*','',x[1],flags=re.I).strip(' -'))
if __name__=='__main__':
    import random; random.seed(1)
    L=[x for x in d['c'] if x[0] not in OV]
    for x in random.sample(L,70): print(f'{x[1][:50]:50} -> {names[x[0]]}')
    c=collections.Counter(names.values()); print([k for k,v in c.items() if v>1])
    json.dump(names,open('/tmp/names.json','w'),ensure_ascii=False)
