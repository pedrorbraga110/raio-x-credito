import json,re,unicodedata,collections
S='/home/user/site/'
d=json.load(open(S+'data.json')); ds=json.load(open(S+'desc.json'))
def nz(s): return unicodedata.normalize('NFKD',s or '').encode('ascii','ignore').decode().upper()
def has(r,t): return re.search(r,t) is not None
def energia(t):
    parts=t.split(' | ')
    if len(parts)>1:
        r=energia(parts[0])
        if r!='Energia – Integrada' or has(r'^(AXIA|EQUATORIAL|NEOENERGIA|ENERGISA S|CPFL ENERGIA|COPEL|CIA PARANAENSE|CEMIG|CIA ENERGETICA DE MINAS|ENGIE|EDP|LIGHT S|CENTRAIS ELET|REDE ENERGIA|CELESC)',parts[0]): return r
        return energia(' '.join(parts[1:]))
    if has(r'GERACAO E TRANSMISS',t): return 'Energia – Geração'
    if has(r'TRANSMISS',t): return 'Energia – Transmissão'
    if has(r'DISTRIBUI\w* DE ENERGIA|DIST DE ENERGIA|DISTRIBUICAO S\.A|FORCA E LUZ|COELBA|COELCE|CELPE|COSERN|ELETROPAULO|AMPLA|ELEKTRO|LIGHT SERVICOS|CEEE-D|ESCELSA|ENERSUL|ENERGIPE|\bRGE\b',t): return 'Energia – Distribuição'
    if has(r'GERACAO|GERADORA|EOLIC|SOLAR|FOTOVOLT|HIDREL|\bUHE\b|\bPCHS?\b|TERMEL|RENOVAV|NORTE ENERGIA|RIO PARANA|RIO PARANAPANEMA|THREE GORGES|AUREN|SERENA|\bCESP\b|STATKRAFT|ENERGET.*MANSO|EMAE|LIGHT ENERGIA|FOZ DO RIO CLARO',t): return 'Energia – Geração'
    if has(r'COMERCIALIZ|\bCOMERC\b|2W ',t): return 'Energia – Comercialização'
    return 'Energia – Integrada'
def transp(t):
    if has(r'FERROVI|MALHA (NORTE|SUL|PAULISTA|CENTRAL|OESTE)|\bRUMO\b|\bMRS\b|\bVLI\b|TRANSNORDESTINA',t): return 'Ferrovias'
    if has(r'AEROPORTO|AIRPORT',t): return 'Aeroportos'
    if has(r'METRO\b|METROPOLITANO|METROVI|LINHA 4|LINHA AMARELA|\bVLT\b|\bBRT\b|ESTAPAR|ALLPARK|GARAGEM|INVEPAR',t): return 'Mobilidade urbana'
    if has(r'RODOVI|RODOANEL|AUTOBAN|AUTOPISTA|AUTO-ESTRADA|PONTE|ECOVIAS|ENTREVIAS|ARTERIS|MOTIVA|\bEPR\b|\bVIA\w*\b|ROTA D|CONCEBRA|ECO\d|CAMINHOS DA SERRA|BR-040|RIO-TERESOPOLIS|RAPOSO|TRIANGULO DO SOL|K-INFRA|CONC\b|CONCESSIONARIA',t): return 'Rodovias'
    if has(r'PORTO|PORTUAR|TERMINAL|HIDROVI|WILSON SONS|LOG-IN|NAVEGA|SANTOS BRASIL|\bCLI\b',t): return 'Portos e navegação'
    if has(r'LOCACAO|LOCADORA|RENT|LOCALIZA|MOVIDA|UNIDAS|\bVAMOS\b|ARMAC|MILLS|LOCAMERICA|AUTOMOB',t): return 'Locação de veículos e equipamentos'
    if has(r'LINHAS AEREAS|\bAZUL\b|\bGOL\b',t): return 'Companhias aéreas'
    return 'Logística e transporte de carga'
B3={ # segmento B3 -> setor (função ou texto)
 'ENERGIA ELETRICA':energia,'GAS':'Gás natural','AGUA E SANEAMENTO':'Saneamento',
 'EXPLORACAO DE RODOVIAS':'Rodovias','TRANSPORTE FERROVIARIO':'Ferrovias','TRANSPORTE HIDROVIARIO':'Portos e navegação','SERVICOS DE APOIO E ARMAZENAGEM':transp,
 'TRANSPORTE AEREO':'Companhias aéreas','TRANSPORTE METROVIARIO':'Mobilidade urbana','TRANSPORTE RODOVIARIO':transp,'ALUGUEL DE CARROS':'Locação de veículos e equipamentos',
 'INCORPORACOES':'Incorporação imobiliária','CONSTRUCAO CIVIL':'Incorporação imobiliária','CONSTRUCAO PESADA':'Construção pesada e engenharia','ENGENHARIA CONSULTIVA':'Construção pesada e engenharia',
 'PRODUTOS PARA CONSTRUCAO':'Materiais de construção','MATERIAL RODOVIARIO':'Veículos e autopeças','AUTOMOVEIS E MOTOCICLETAS':'Veículos e autopeças','MATERIAL DE TRANSPORTE':'Veículos e autopeças',
 'MATERIAL AERONAUTICO E DE DEFESA':'Máquinas e equipamentos','ARMAS E MUNICOES':'Máquinas e equipamentos','MOTORES . COMPRESSORES E OUTROS':'Máquinas e equipamentos','MAQ. E EQUIP. CONSTRUCAO E AGRICOLAS':'Máquinas e equipamentos','MAQ. E EQUIP. INDUSTRIAIS':'Máquinas e equipamentos','MAQUINAS E EQUIPAMENTOS':'Máquinas e equipamentos',
 'ELETRODOMESTICOS':'Bens de consumo duráveis','MOVEIS':'Bens de consumo duráveis','UTENSILIOS DOMESTICOS':'Bens de consumo duráveis','BICICLETAS':'Bens de consumo duráveis','BRINQUEDOS E JOGOS':'Bens de consumo duráveis',
 'PRODUTOS DIVERSOS':'Varejo','TECIDOS. VESTUARIO E CALCADOS':'Varejo','ALIMENTOS':'Varejo','MEDICAMENTOS':'Farmácias e distribuição farma','MEDICAMENTOS E OUTROS PRODUTOS':None,
 'PROGRAMAS DE FIDELIZACAO':'Serviços diversos','SERVICOS EDUCACIONAIS':'Educação','HOTELARIA':'Turismo, hotelaria e lazer','RESTAURANTE E SIMILARES':'Restaurantes',
 'ACESSORIOS':'Têxtil, vestuário e calçados','CALCADOS':'Têxtil, vestuário e calçados','FIOS E TECIDOS':'Têxtil, vestuário e calçados','VESTUARIO':'Têxtil, vestuário e calçados',
 'ATIVIDADES ESPORTIVAS':'Turismo, hotelaria e lazer','PRODUCAO DE EVENTOS E SHOWS':'Turismo, hotelaria e lazer','VIAGENS E TURISMO':'Turismo, hotelaria e lazer',
 'AGRICULTURA':'Agronegócio','ALIMENTOS DIVERSOS':'Alimentos e bebidas','ACUCAR E ALCOOL':'Açúcar, etanol e bioenergia','CARNES E DERIVADOS':'Proteínas','CERVEJAS E REFRIGERANTES':'Alimentos e bebidas',
 'PRODUTOS DE LIMPEZA':'Higiene, beleza e farma','PRODUTOS DE USO PESSOAL':'Higiene, beleza e farma','EQUIPAMENTOS':'Saúde','SERV.MED.HOSPIT..ANALISES E DIAGNOSTICOS':'Saúde',
 'EXPLORACAO DE IMOVEIS':'Shoppings e propriedades','INTERMEDIACAO IMOBILIARIA':'Shoppings e propriedades','HOLDINGS DIVERSIFICADAS':'Holdings diversificadas','BANCOS':'Bancos',
 'OUTROS INTERMEDIARIOS FINANCEIROS':'Serviços financeiros','SOC. ARRENDAMENTO MERCANTIL':'Serviços financeiros','SERVICOS FINANCEIROS DIVERSOS':'Serviços financeiros',
 'CORRETORAS DE SEGUROS E RESSEGUROS':'Seguros e previdência','RESSEGURADORAS':'Seguros e previdência','SEGURADORAS':'Seguros e previdência','SECURITIZADORAS DE RECEBIVEIS':'Securitizadoras',
 'EMBALAGENS':'Embalagens','MADEIRA':'Papel, celulose e madeira','PAPEL E CELULOSE':'Papel, celulose e madeira','MATERIAIS DIVERSOS':'Química, petroquímica e fertilizantes','MINERAIS METALICOS':'Mineração',
 'FERTILIZANTES E DEFENSIVOS':'Química, petroquímica e fertilizantes','PETROQUIMICOS':'Química, petroquímica e fertilizantes','QUIMICOS DIVERSOS':'Química, petroquímica e fertilizantes',
 'ARTEFATOS DE COBRE':'Siderurgia e metalurgia','ARTEFATOS DE FERRO E ACO':'Siderurgia e metalurgia','SIDERURGIA':'Siderurgia e metalurgia',
 'DISTRIBUICAO DE COMBUSTIVEIS':'Distribuição de combustíveis','EQUIPAMENTOS E SERVICOS':'Petróleo e gás','EXPLORACAO. REFINO E DISTRIBUICAO':'Petróleo e gás',
 'TELECOMUNICACOES':'Telecomunicações','PROGRAMAS E SERVICOS':'Tecnologia e mídia','COMPUTADORES E EQUIPAMENTOS':'Tecnologia e mídia',
}
NAME=[ # regras fortes pelo nome
 ('Securitizadoras',r'SECURITIZ|\bCIA SEC\b'),('Bancos',r'^BANCO|^BCO\b|\bBANCO\b(?!.*(PAGAMENTO|ARMAZENS))'),
 ('Seguros e previdência',r'SEGURADORA|RESSEGUR|SUL AMERICA|PORTO SEGURO|\bSEGUROS\b'),
 (energia,r'ENERGIA ELETRICA|ENERGETICA|ELETRICIDADE|CENTRAIS ELET|TRANSMISSORA|TRANSMISSAO DE ENERGIA|DISTRIBUIDORA DE ENERGIA|GERACAO DE ENERGIA|TERMELETRICA|EOLIC|ENERGIAS RENOVAVEIS|\bUHE\b|\bPCHS\b|^AXIA|AUREN|SERENA|NEOENERGIA|ENERGISA|EQUATORIAL|CPFL|COPEL|CEMIG|ALUPAR|ENGIE|\bEDP\b|^LIGHT|FORCA E LUZ|COMERC ENERGIA'),
 ('Saneamento',r'SANEAMENTO|AGUAS? E ESGOTO|^AGUAS |\bIGUA\b|AEGEA|PROLAGOS|BRK AMBIENTAL|SANEPAR|COPASA|SABESP|CEDAE|SANASA'),
 ('Gás natural',r'\bGAS\b|COMGAS|GASMIG|TRANSPORTADORA DO SUDESTE'),
 (transp,r'RODOVI|RODOANEL|AUTOPISTA|CONC\b|CONCESSIONARIA|AEROPORTO|FERROVI|METRO\b|METROPOLITANO|METROVI|PORTO |PORTUAR|TERMINAL|HIDROVI|NAVEGACAO|LOCACAO|LOCADORA|RENT.A.CAR|^EPR\b|^VIA|AUTO-ESTRADA'),
 ('Educação',r'EDUCA|ENSINO'),('Saúde',r'HOSPITAL|DIAGNOSTIC|ONCOCLINICAS|\bSAUDE\b'),
 ('Farmácias e distribuição farma',r'DROGASIL|DROGARIA|PAGUE MENOS|FARMACIA|D1000|DIMED|DISTRIB PROD FARMACEUTICOS|CM HOSPITALAR|ELFA MEDICAMENTOS'),
 ('Incorporação imobiliária',r'INCORPORA|REALTY|DESENVOLVIMENTO IMOBILI|EMPREENDIMENTOS IMOBILI|RESIDENCIAL|CONSTRUTORA'),
 ('Proteínas',r'^JBS|MARFRIG|MINERVA|^BRF\b|^J&F|GRANJA'),('Açúcar, etanol e bioenergia',r'ACUCAR|BIOENERGIA|JALLES|SAO MARTINHO|BIOSEV|RAIZEN'),
 ('Petróleo e gás',r'PETROLEO|PETROBRAS|^PRIO|REFINARIA|ENAUTA|BRAVA ENERGIA|PETRORECONCAVO|ENEVA|ORIGEM ENERGIA'),
 ('Distribuição de combustíveis',r'^VIBRA|^ULTRAPAR|^COSAN'),
 ('Resíduos e serviços ambientais',r'RESIDUO|ESSENCIS|ORIZON|ENGENHARIA AMBIENTAL|AMBIPAR|ENVIRONMENTAL ESG'),
 ('Mineração',r'MINERACAO|MINERALS|BRADESPAR|^VALE S'),
 ('Shoppings e propriedades',r'SHOPPING|MULTIPLAN|IGUATEMI|ALLOS|BR MALLS|BR PROPERTIES|COMMERCIAL PROPERTIES|TERRENOS'),
]
CVM={'SERVICOS TRANSPORTE E LOGISTICA':transp,'ENERGIA ELETRICA':energia,'SANEAMENTO, SERV. AGUA E GAS':'Saneamento','CONSTRUCAO CIVIL, MAT. CONSTR. E DECORACAO':'Incorporação imobiliária',
 'CONST. CIVIL, MAT. CONST. E DECORACAO':'Incorporação imobiliária','COMERCIO (ATACADO E VAREJO)':'Varejo','MAQUINAS, EQUIPAMENTOS, VEICULOS E PECAS':'Máquinas e equipamentos','MAQS., EQUIP., VEIC. E PECAS':'Máquinas e equipamentos',
 'TEXTIL E VESTUARIO':'Têxtil, vestuário e calçados','COMUNICACAO E INFORMATICA':'Tecnologia e mídia','METALURGIA E SIDERURGIA':'Siderurgia e metalurgia','ALIMENTOS':'Alimentos e bebidas',
 'SERVICOS MEDICOS':'Saúde','TELECOMUNICACOES':'Telecomunicações','AGRICULTURA (ACUCAR, ALCOOL E CANA)':'Agronegócio','PETROLEO E GAS':'Petróleo e gás','FARMACEUTICO E HIGIENE':'Higiene, beleza e farma',
 'EDUCACAO':'Educação','PETROQUIMICOS E BORRACHA':'Química, petroquímica e fertilizantes','BRINQUEDOS E LAZER':'Turismo, hotelaria e lazer','HOSPEDAGEM E TURISMO':'Turismo, hotelaria e lazer',
 'INTERMEDIACAO FINANCEIRA':'Serviços financeiros','ARRENDAMENTO MERCANTIL':'Serviços financeiros','CREDITO IMOBILIARIO':'Serviços financeiros','BOLSAS DE VALORES/MERCADORIAS E FUTUROS':'Serviços financeiros',
 'SEGURADORAS E CORRETORAS':'Seguros e previdência','BANCOS':'Bancos','PAPEL E CELULOSE':'Papel, celulose e madeira','EXTRACAO MINERAL':'Mineração','BEBIDAS E FUMO':'Alimentos e bebidas',
 'EMBALAGENS':'Embalagens','REFLORESTAMENTO':'Papel, celulose e madeira','SECURITIZACAO DE RECEBIVEIS':'Securitizadoras'}
FIX={ # ajustes manuais pontuais (cd -> setor)
 '025003':'Logística e transporte de carga','025712':'Serviços diversos','021610':'Serviços financeiros','021733':'Serviços financeiros','026140':'Serviços financeiros','027774':'Agronegócio',
 '027553':'Agronegócio','025950':'Agronegócio','024260':'Turismo, hotelaria e lazer','024317':'Restaurantes','023574':'Restaurantes','026379':'Restaurantes','027014':'Alimentos e bebidas',
 '014109':'Veículos e autopeças','006211':'Veículos e autopeças','011932':'Veículos e autopeças','008451':'Veículos e autopeças','008575':'Veículos e autopeças','025801':'Veículos e autopeças','011070':'Veículos e autopeças',
 '020087':'Máquinas e equipamentos','005410':'Máquinas e equipamentos','014346':'Bens de consumo duráveis','019550':'Higiene, beleza e farma','024783':'Higiene, beleza e farma',
 '025682':'Farmácias e distribuição farma','020346':'Farmácias e distribuição farma','007617':'Holdings diversificadas','016772':'Holdings diversificadas','027111':'Serviços financeiros',
 '080209':'Serviços financeiros','080217':'Bancos','027073':'Resíduos e serviços ambientais','025127':'Gás natural','023531':'Telecomunicações','027022':'Telecomunicações',
 '024961':'Resíduos e serviços ambientais','017892':'Portos e navegação','024066':'Portos e navegação','026247':'Portos e navegação','023515':'Aeroportos','024953':'Mobilidade urbana',
 '025410':'Varejo','024694':'Varejo','027529':'Varejo','027766':'Varejo','025089':'Varejo','004669':'Varejo','022349':'Varejo','025011':'Varejo','025542':'Varejo','026760':'Varejo',
 '013773':'Materiais de construção','026255':'Materiais de construção','027189':'Materiais de construção','025992':'Materiais de construção','005770':'Materiais de construção','021091':'Materiais de construção',
 '024236':'Construção pesada e engenharia','080187':'Mineração','080233':'Proteínas','028142':'Proteínas','009067':'Papel, celulose e madeira','026115':'Papel, celulose e madeira',
 '026301':'Química, petroquímica e fertilizantes','020621':'Química, petroquímica e fertilizantes','025658':'Agronegócio','023507':'Higiene, beleza e farma','020125':'Saúde','027618':'Saúde',
 '022497':'Saúde','026700':'Higiene, beleza e farma','026867':'Higiene, beleza e farma','024627':'Higiene, beleza e farma','026182':'Higiene, beleza e farma','021431':'Higiene, beleza e farma',
 '024008':'Holdings diversificadas','025291':'Petróleo e gás','027227':'Petróleo e gás','021237':'Petróleo e gás','022187':'Petróleo e gás','027740':'Petróleo e gás','024824':'Varejo','022977':'Energia – Geração','021490':'Energia – Transmissão','018376':'Energia – Transmissão','025984':'Siderurgia e metalurgia','080225':'Varejo','057886':'Bancos',
 '004782':'Construção pesada e engenharia','011207':'Construção pesada e engenharia','026565':'Rodovias','026328':'Rodovias','027197':'Locação de veículos e equipamentos','025739':'Locação de veículos e equipamentos',
 '025933':'Agronegócio','024473':'Shoppings e propriedades','027669':'Saúde','027413':'Varejo','027707':'Varejo','026506':'Têxtil, vestuário e calçados','024805':'Varejo','009083':'Siderurgia e metalurgia',
 '018708':'Holdings diversificadas','019100':'Serviços diversos','025160':'Logística e transporte de carga','028045':'Ferrovias','020800':'Logística e transporte de carga','019739':'Locação de veículos e equipamentos',
}
DESC=[(s,r) for s,r in NAME]+[('Tecnologia e mídia',r'SOFTWARE|TECNOLOGIA DA INFORMACAO|INTERNET|PLATAFORMA DIGITAL'),('Agronegócio',r'AGRICOLA|AGRONEG|GRAOS'),('Holdings diversificadas',r'PARTICIPACAO EM OUTRAS|HOLDING')]
def pick(v,t): return v(t) if callable(v) else v
def classify(x):
    cd=x[0]
    if cd in FIX: return FIX[cd]
    e=ds.get(cd,{}); b=e.get('b') or []; w=e.get('w') or []
    name=nz(x[1]); seg=nz(b[1]).split(' / ')[-1].strip() if len(b)>1 and b[1] else ''; at=nz(b[2] if len(b)>2 else ''); wd=nz(w[1] if len(w)>1 else '')
    cvm=re.sub(r'EMP\. ADM\. PART\. - ','',nz(x[3])).strip(); allt=' | '.join([name,at,wd])
    nt=name+' | '+at
    for s,r in NAME:
        if has(r,name): return pick(s,nt)
    sub=nz(b[1]).split(' / ')[1].strip() if len(b)>1 and b[1] and b[1].count('/')>=2 else ''
    if sub=='COMERCIO' and seg!='MEDICAMENTOS': return 'Varejo'
    if seg in B3 and B3[seg]: return pick(B3[seg],nt)
    if cvm in CVM:
        v=CVM[cvm]
        if v=='Saneamento' and has(r'\bGAS\b',name): v='Gás natural'
        if v=='Agronegócio' and has(r'USINA|ACUCAR|ALCOOL|ETANOL',allt): v='Açúcar, etanol e bioenergia'
        if v=='Máquinas e equipamentos' and has(r'VEICUL|PECAS|AUTOPE|RODOVIARIO',allt): v='Veículos e autopeças'
        if v=='Varejo' and has(r'MEDICAMENT|FARMAC',allt): v='Farmácias e distribuição farma'
        return pick(v,nt)
    for s,r in DESC:
        if has(r,at+' | '+wd): return pick(s,nt)
    return 'Holdings diversificadas' if ('SEM SETOR' in nz(x[3]) or has(r'PARTICIPA|HOLDING|INVEST|CAPITAL',name)) else 'Outros'
out={x[0]:classify(x) for x in d['c']}
if __name__=='__main__':
    c=collections.Counter(out.values())
    for k,v in c.most_common(): print(v,k)
    json.dump(out,open('/tmp/sect.json','w'),ensure_ascii=False)
