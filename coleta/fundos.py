"""Fluxo dos fundos de crédito privado, a partir dos dados abertos da CVM.

Fontes (dados.cvm.gov.br):
  - FI/CAD/DADOS/registro_fundo_classe.zip: cadastro de fundos e classes (Res. 175), com
    classificação ANBIMA, gestor, público, exclusivo e se é classe de cotas (CIC/FIC).
  - FI/DOC/INF_DIARIO/DADOS/inf_diario_fi_AAAAMM.zip: informe diário (PL, captação, resgate).

Categorias (taxonomia própria, por classe):
  inc = Incentivadas (Lei 12.431): nome com INCENTIVAD / INFRA / 12.431
  liv = Crédito livre: renda fixa com classificação ANBIMA "Crédito Livre"
  hg  = Crédito high grade: renda fixa "crédito privado" no nome ou deb. no nome, fora das anteriores
Saída: dados/fundos.json (séries diárias por categoria e lista de fundos com janelas de fluxo).
"""
import csv, gzip, io, json, os, re, sys, time, zipfile, datetime, unicodedata, collections
import urllib.request

INICIO = datetime.date(2025, 1, 1)
OUT = 'dados/fundos.json'
DIAG = 'dados/fundos_diag.txt'
CDA = 'dados/cda_resumo.json.gz'
TESOURARIA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fundos_tesouraria.txt')
UA = {'User-Agent': 'Mozilla/5.0 (raio-x-credito coleta)'}
BASE = 'https://dados.cvm.gov.br/dados/FI/'


def get(url, tries=4, timeout=300):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))


def sem_acento(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s or '') if unicodedata.category(c) != 'Mn').upper()


dig = lambda s: re.sub(r'\D', '', s or '')
R_INC = re.compile(r'INCENTIVAD|\bINFRA|12\.?431|\bDEB\w* INC')
R_CP = re.compile(r'CRED(ITO)?\.? ?PRIV|\bCP\b|DEBENTURE|\bDEB\b|CREDITO CORPORATIVO|HIGH ?GRADE|HIGH ?YIELD')
R_CIC = re.compile(r'\bFIC\b|\bCIC\b|\bFICFI|EM COTAS|\bCOTAS DE F')
R_ETF = re.compile(r'FUNDO DE INDICE|\bETF\b')
R_ZERA = re.compile(r'ZERAGEM|\bCFIN\b')
R_CAIXA = re.compile(r'\bCFIN\b|LIQUIDEZ|TITULOS PUBLICOS|TESOURARIA|\bSOBERANO\b|REFERENCIADO DI\b(?!.*CRED)')

LIMPA = [r'\bLTDA\b\.?', r'\bS\.?\s?A\.?$', r'\bS/A\b', r'\bEIRELI\b', r'\bDISTRIBUIDORA DE TITULOS E VALORES MOBILIARIOS\b',
         r'\bDTVM\b', r'\bGESTAO DE RECURSOS\b', r'\bGESTAO DE INVESTIMENTOS\b', r'\bGESTORA DE RECURSOS\b', r'\bADMINISTRACAO DE RECURSOS\b',
         r'\bGESTAO DE ATIVOS\b', r'\bADMINISTRADORA DE RECURSOS\b', r'\bINVESTIMENTOS\b', r'\bGESTAO\b', r'\bGESTORA\b', r'\bCAPITAL\b(?= *$)',
         r'(?<!\bDO )\bBRASIL\b(?= *$)', r'[-,.]+\s*$']
MARCAS = [('ITAU UNIBANCO ASSET', 'Itaú Asset'), ('ITAU DTVM', 'Itaú Asset'), ('BB GESTAO DE RECURSOS', 'BB Asset'), ('BB ASSET', 'BB Asset'),
          ('BANCO BRADESCO', 'Bradesco Asset'), ('BRAM', 'Bradesco Asset'), ('BRADESCO ASSET', 'Bradesco Asset'),
          ('SANTANDER', 'Santander Asset'), ('CAIXA ECONOMICA', 'Caixa Asset'), ('CAIXA DTVM', 'Caixa Asset'), ('CAIXA ASSET', 'Caixa Asset'),
          ('BTG PACTUAL', 'BTG Pactual'), ('XP ALLOCATION', 'XP Allocation'), ('XP GESTAO', 'XP Asset'), ('XP VISTA', 'XP Asset'),
          ('KINEA', 'Kinea'), ('SPARTA', 'Sparta'), ('ARX', 'ARX'), ('CAPITANIA', 'Capitânia'), ('AZ QUEST', 'AZ Quest'),
          ('IBIUNA', 'Ibiuna'), ('SPX', 'SPX'), ('VINCI', 'Vinci'), ('JGP', 'JGP'), ('RIO BRAVO', 'Rio Bravo'), ('AUGME', 'Augme'),
          ('ICATU', 'Icatu Vanguarda'), ('SICREDI', 'Sicredi'), ('SICOOB', 'Sicoob'), ('SAFRA', 'Safra'), ('BNP PARIBAS', 'BNP Paribas'),
          ('PLURAL', 'Plural'), ('GENIAL', 'Genial'), ('OPPORTUNITY', 'Opportunity'), ('ABSOLUTE', 'Absolute'), ('LEGACY', 'Legacy'),
          ('ITAU', 'Itaú Asset'), ('BANCO DO BRASIL', 'BB Asset'), ('UBS', 'UBS'), ('JP MORGAN', 'J.P. Morgan'), ('MAG ', 'MAG'),
          ('SULAMERICA', 'SulAmérica'), ('SUL AMERICA', 'SulAmérica'), ('BANCO DO NORDESTE', 'BNB'), ('PORTO', 'Porto Asset'), ('BANRISUL', 'Banrisul'), ('DAYCOVAL', 'Daycoval'), ('VALORA', 'Valora'),
          ('POLO', 'Polo'), ('QUASAR', 'Quasar'), ('CANVAS', 'Canvas'), ('TAG ', 'TAG'), ('WESTERN ASSET', 'Western Asset'), ('ITAU', 'Itaú Asset')]


def gestor_curto(n):
    s = sem_acento(n).strip()
    for k, v in MARCAS:
        if s.startswith(k) or f' {k}' in f' {s}'[:len(k) + 25]:
            return v
    for p in LIMPA:
        s = re.sub(p, '', s).strip()
    s = re.sub(r'\s+', ' ', s).strip(' -.,')
    keep = {'BB', 'XP', 'BTG', 'JGP', 'SPX', 'ARX', 'AZ', 'BNP', 'UBS', 'TAG', 'MAG', 'RBR', 'VBI', 'CSHG', 'BV', 'ASA', 'GTI', 'QR', 'ACE'}
    orig = {sem_acento(w): w for w in re.sub(r'[^\w&/.-]+', ' ', (n or '').upper()).split()}
    s = ' '.join(orig.get(w, w) for w in s.split())
    keep = keep | {sem_acento(w) for w in keep}
    low = {'DE', 'DO', 'DA', 'DOS', 'DAS', 'E'}
    return ' '.join(w if w in keep else w.lower() if w in low and i else w.capitalize() for i, w in enumerate(s.split())) or (n or '').title()


def nome_fundo(n):
    s = re.sub(r'\s+', ' ', n or '').strip()
    s = re.sub(r'\s*[-–]?\s*(RESPONSABILIDADE LIMITADA|RESP\.? LIMITADA|RESP\.? LTDA\.?|RESP LIM|RL)\s*$', '', s, flags=re.I)
    return s.strip(' -')


def classifica(nm, cl, anb):
    """Categoria de exibição. A entrada na base depende da carteira (ver aplica_cda)."""
    if cl in ('Ações', 'Fundo de Ações') or anb.startswith('Ações') or 'Ações' in anb or nm.startswith('FUNDO DE INVESTIMENTO IMOBILIARIO'):
        return None
    if R_INC.search(nm):
        return 'inc'
    return 'nor'


def aplica_cda(cad, diag):
    """Só masters (até 25% do PL em cotas de fundos) com pelo menos 10% do PL em crédito privado."""
    cda = json.load(gzip.open(CDA, 'rt'))['f']
    fora = collections.Counter()
    tes = {re.sub(r'\D', '', l) for l in open(TESOURARIA, encoding='utf-8') if l.strip() and not l.lstrip().startswith('#')}
    for cn in list(cad):
        if cn in tes:
            fora['fundo de tesouraria (lista coleta/fundos_tesouraria.txt)'] += 1; del cad[cn]; continue
        c = cda.get(cn)
        if not c or c[1] <= 0:
            fora['sem carteira'] += 1; del cad[cn]; continue
        mes, pl, cred, cotas = c[0], c[1], c[2], c[3]
        if pl < 1 or cred / pl > 2:
            fora['carteira inconsistente (PL < R$ 1 mi ou crédito > 200% do PL)'] += 1; del cad[cn]; continue
        if R_ZERA.search(sem_acento(cad[cn]['n'])):
            fora['tesouraria de cooperativa (zeragem/CFIN)'] += 1; del cad[cn]; continue
        if cotas / pl > .25:
            fora['mais de 25% em cotas'] += 1; del cad[cn]; continue
        pc = cred / pl
        if pc < .10:
            fora['menos de 10% em crédito'] += 1; del cad[cn]; continue
        cad[cn].update(pc=round(pc * 100, 2), pq=round(cotas / pl * 100, 2), mes=mes, b=min(10, int(pc * 10)),
                       det=[round(x / pl * 100, 2) for x in c[4:10]])
    diag.append(f'filtro da carteira: ficam {len(cad)}; saem {dict(fora)}')
    diag.append('faixas de % em crédito: ' + str(sorted(collections.Counter(v['b'] for v in cad.values()).items())))
    diag.append('mês da carteira: ' + str(sorted(collections.Counter(v['mes'] for v in cad.values()).items())))


def cadastro(diag):
    z = zipfile.ZipFile(io.BytesIO(get(BASE + 'CAD/DADOS/registro_fundo_classe.zip')))
    rd = lambda n: list(csv.DictReader(io.StringIO(z.read(n).decode('latin-1')), delimiter=';'))
    fundos = {r['ID_Registro_Fundo']: r for r in rd('registro_fundo.csv')}
    classes = rd('registro_classe.csv')
    diag.append('Classe_Cotas: ' + str(collections.Counter(r['Classe_Cotas'] for r in classes).most_common()))
    cad = {}
    for c in classes:
        if 'FIF' not in c['Tipo_Classe'] or 'FAPI' in c['Tipo_Classe']:
            continue
        nm = sem_acento(c['Denominacao_Social'])
        anb = c['Classificacao_Anbima']
        cat = classifica(nm, c['Classificacao'], anb)
        if not cat:
            continue
        f = fundos.get(c['ID_Registro_Fundo'], {})
        cic = 1 if (c['Classe_Cotas'] == 'S' or R_CIC.search(nm)) else 0
        exc = 1 if c['Exclusivo'] == 'S' else 0
        prev = 1 if 'Previd' in anb or 'PREVID' in nm else 0
        cad[dig(c['CNPJ_Classe'])] = dict(n=nome_fundo(c['Denominacao_Social']), cat=cat, cic=cic, exc=exc, prev=prev,
                                          g=gestor_curto(f.get('Gestor', '')), gc=dig(f.get('CPF_CNPJ_Gestor', '')),
                                          anb=anb, pub=c['Publico_Alvo'])
    # fundos antigos (cadastro anterior à Res. 175, inclusive cancelados): mantêm o histórico de quem migrou de CNPJ
    try:
        rows = list(csv.DictReader(io.StringIO(get(BASE + 'CAD/DADOS/cad_fi.csv').decode('latin-1')), delimiter=';'))
        diag.append('cad_fi cols: ' + str(list(rows[0].keys())))
        n0 = 0
        for r in rows:
            cn = dig(r.get('CNPJ_FUNDO'))
            if not cn or cn in cad:
                continue
            nm = sem_acento(r.get('DENOM_SOCIAL'))
            cat = classifica(nm, r.get('CLASSE') or '', r.get('CLASSE_ANBIMA') or '')
            if not cat:
                continue
            cic = 1 if (r.get('FUNDO_COTAS') == 'S' or R_CIC.search(nm)) else 0
            cad[cn] = dict(n=nome_fundo(r.get('DENOM_SOCIAL')), cat=cat, cic=cic, exc=1 if r.get('FUNDO_EXCLUSIVO') == 'S' else 0,
                           prev=1 if 'PREVID' in nm or 'Previd' in (r.get('CLASSE_ANBIMA') or '') else 0,
                           g=gestor_curto(r.get('GESTOR', '')), gc=dig(r.get('CPF_CNPJ_GESTOR', '')), anb=r.get('CLASSE_ANBIMA') or '', pub='')
            n0 += 1
        diag.append(f'fundos antigos (cad_fi) acrescentados: {n0}')
    except Exception as e:
        diag.append(f'cad_fi falhou: {e}')
    aplica_cda(cad, diag)
    diag.append('classes de crédito: ' + str(collections.Counter(v['cat'] for v in cad.values())))
    return cad


def cdi_diario(diag):
    """CDI diário (% ao dia) do Banco Central, série SGS 12: {data ISO: taxa}."""
    ini = INICIO - datetime.timedelta(days=400)
    url = (f'https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados?formato=json'
           f'&dataInicial={ini:%d/%m/%Y}&dataFinal={datetime.date.today():%d/%m/%Y}')
    try:
        js = json.loads(get(url, timeout=120))
        out = {f"{x['data'][6:]}-{x['data'][3:5]}-{x['data'][:2]}": float(x['valor']) for x in js}
        diag.append(f'CDI: {len(out)} dias, último {max(out)}')
        return out
    except Exception as e:
        diag.append(f'CDI falhou: {e}')
        return {}


def rentab(cn, cotas, plsub, jan, cdi):
    """Rentabilidade (%) e % do CDI por janela, pela cota da classe (ou da maior subclasse).
    Janela com salto diário de cota acima de 25% (cota quebrada, amortização, grupamento) fica vazia."""
    sub = '' if '' in cotas[cn] else max(plsub[cn], key=plsub[cn].get, default=None)
    if sub is None:
        return [None] * (2 * len(jan))
    q = sorted(cotas[cn][sub].items())
    if len(q) < 2:
        return [None] * (2 * len(jan))
    ds = [d for d, _ in q]
    quebra = [i for i in range(1, len(q)) if abs(q[i][1] / q[i - 1][1] - 1) > .25]
    dl, ql = q[-1]
    cd = sorted(d for d in cdi if d <= dl)
    rs, cs = [], []
    for k, d0 in jan.items():
        d0s = d0.isoformat()
        # base: última cota antes do início da janela (mês/ano) ou até o início (janelas corridas)
        i = None
        for j in range(len(ds) - 1, -1, -1):
            if (ds[j] < d0s) if k in ('mtd', 'ytd') else (ds[j] <= d0s):
                i = j
                break
        if i is None or any(i < b <= len(q) - 1 for b in quebra) or (datetime.date.fromisoformat(d0s) - datetime.date.fromisoformat(ds[i])).days > 10:
            rs.append(None); cs.append(None); continue
        r = (ql / q[i][1] - 1) * 100
        fc = 1.0
        for d in cd:
            if ds[i] < d <= dl:
                fc *= 1 + cdi[d] / 100
        c = (fc - 1) * 100
        rs.append(round(r, 2))
        cs.append(round(r / c * 100, 2) if c > 0.05 else None)
    return rs + cs


def meses(ate):
    m = INICIO.replace(day=1)
    while m <= ate:
        yield m
        m = (m + datetime.timedelta(days=32)).replace(day=1)


def main():
    diag = []
    cad = cadastro(diag)
    hoje = datetime.date.today()
    # por (cnpj, data): linha da classe; se só houver subclasses, soma as subclasses
    serie = collections.defaultdict(lambda: [0.0, 0.0, 0.0])  # (cat,cic,exc,prev,data) -> capt, resg, pl
    porfundo = collections.defaultdict(list)  # cnpj -> [(data, capt, resg, pl, cot)]
    cotas = collections.defaultdict(lambda: collections.defaultdict(dict))  # cnpj -> subclasse ('' = classe) -> data -> cota
    plsub = collections.defaultdict(dict)  # cnpj -> subclasse -> último PL
    nsub = 0
    for m in meses(hoje):
        url = f'{BASE}DOC/INF_DIARIO/DADOS/inf_diario_fi_{m:%Y%m}.zip'
        try:
            z = zipfile.ZipFile(io.BytesIO(get(url)))
        except Exception as e:
            diag.append(f'falhou {url}: {e}')
            continue
        dia = collections.defaultdict(lambda: {'c': None, 's': []})
        for n in z.namelist():
            for r in csv.DictReader(io.StringIO(z.read(n).decode('latin-1')), delimiter=';'):
                cn = dig(r['CNPJ_FUNDO_CLASSE'])
                if cn not in cad:
                    continue
                v = (float(r['CAPTC_DIA'] or 0), float(r['RESG_DIA'] or 0), float(r['VL_PATRIM_LIQ'] or 0), int(float(r['NR_COTST'] or 0)))
                k = (cn, r['DT_COMPTC'])
                q = float(r['VL_QUOTA'] or 0)
                if q > 0:
                    sb = r.get('ID_SUBCLASSE') or ''
                    cotas[cn][sb][r['DT_COMPTC']] = q
                    plsub[cn][sb] = v[2]
                if r.get('ID_SUBCLASSE'):
                    dia[k]['s'].append(v)
                else:
                    dia[k]['c'] = v
        for (cn, d), x in dia.items():
            if x['c'] is None:
                nsub += 1
                v = tuple(sum(t[i] for t in x['s']) for i in range(4))
            else:
                v = x['c']
            f = cad[cn]
            s = serie[(f['cat'], f['exc'], f['b'], d)]
            s[0] += v[0]; s[1] += v[1]
            porfundo[cn].append((d,) + v)
        diag.append(f'{m:%Y-%m}: {len(dia)} linhas de crédito')
    diag.append(f'datas só com subclasses somadas: {nsub}')
    datas = sorted({k[3] for k in serie})
    # feriados: dias em que quase ninguém entregou informe saem da série
    cont0 = collections.Counter(r[0] for rows in porfundo.values() for r in rows)
    med = sorted(cont0.values())[len(cont0) // 2]
    fer = {d for d in datas if cont0[d] < .1 * med}
    diag.append(f'dias descartados (quase sem informe): {sorted(fer)}')
    datas = [d for d in datas if d not in fer]
    # PL: repete o último PL informado por até 7 dias corridos, para que fundos que entregam com atraso
    # (ou em dias alternados) não façam o patrimônio cair de um dia para o outro
    dd = [datetime.date.fromisoformat(d) for d in datas]
    for cn, rows in porfundo.items():
        rows.sort()
        f = cad[cn]
        base = (f['cat'], f['exc'], f['b'])
        j = 0
        for i, d in enumerate(datas):
            while j + 1 < len(rows) and rows[j + 1][0] <= d:
                j += 1
            r = rows[j]
            if r[0] > d:
                continue
            if (dd[i] - datetime.date.fromisoformat(r[0])).days > 7:
                continue
            serie[base + (d,)][2] += r[3]
    # descarta o último dia se poucas classes reportaram (arquivo do dia ainda incompleto)
    cont = collections.Counter(r[0] for rows in porfundo.values() for r in rows)
    ult = datas[-1]
    d_ult = datetime.date.fromisoformat(ult)
    chaves = sorted({k[:3] for k in serie})
    S = {'|'.join(map(str, c)): [[round((serie[c + (d,)][0] - serie[c + (d,)][1]) / 1e6, 2), round(serie[c + (d,)][2] / 1e6, 2)] if (c + (d,)) in serie else [0, 0] for d in datas] for c in chaves}
    # janelas por fundo
    jan = {'mtd': d_ult.replace(day=1), 'd30': d_ult - datetime.timedelta(days=30), 'd90': d_ult - datetime.timedelta(days=90),
           'ytd': d_ult.replace(month=1, day=1), 'd365': d_ult - datetime.timedelta(days=365)}
    cdi = cdi_diario(diag)
    gest = {}
    F = []
    for cn, rows in porfundo.items():
        rows.sort()
        f = cad[cn]
        last = rows[-1]
        if last[0] < (d_ult - datetime.timedelta(days=20)).isoformat():
            continue  # parou de reportar
        w = []
        for k, d0 in jan.items():
            d0s = d0.isoformat()
            w.append(round(sum(r[1] - r[2] for r in rows if r[0] > d0s or (k in ('mtd', 'ytd') and r[0] >= d0s)) / 1e6, 2))
        pl0 = next((r[3] for r in rows if r[0] >= jan['d365'].isoformat()), rows[0][3])
        rt = rentab(cn, cotas, plsub, jan, cdi)
        gn = f['g'] or 'Gestor não informado'
        gi = gest.setdefault(gn, [len(gest), gn])[0]  # agrupa pelo nome comercial (uma casa pode ter vários CNPJs)
        F.append([f['n'], gi, f['cat'], f['exc'], f['pc'], f['pq'], round(last[3] / 1e6, 2), last[4], cn, f['mes'], f['det']] + w + rt)
    G = [None] * len(gest)
    for k, (i, n) in gest.items():
        G[i] = n
    out = {'gen': datetime.datetime.utcnow().isoformat(timespec='seconds') + 'Z', 'ini': datas[0], 'ult': ult,
           'jan': list(jan.keys()), 'janIni': {k: v.isoformat() for k, v in jan.items()},
           'cats': {'inc': 'Incentivados (Lei 12.431)', 'nor': 'Normais'},
           'datas': datas, 'S': S, 'G': G,
           'Fcols': ['nome', 'gestor', 'cat', 'exc', 'pcred', 'pcotas', 'pl', 'cotistas', 'cnpj', 'mescda', 'det'] + list(jan.keys())
           + ['r_' + k for k in jan] + ['c_' + k for k in jan], 'F': F,
           'nreport': [cont[d] for d in datas]}
    os.makedirs('dados', exist_ok=True)
    json.dump(out, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    diag.append(f'datas {datas[0]}..{ult} ({len(datas)}), fundos ativos {len(F)}, gestores {len(G)}, tamanho {os.path.getsize(OUT)}')
    diag.append('últimos dias (classes reportando): ' + str([(d, cont[d]) for d in datas[-8:]]))
    for c in ('inc', 'nor'):
        ks = [k for k in S if k.startswith(c + '|')]
        lin = []
        for i, d in enumerate(datas):
            if i + 1 < len(datas) and datas[i + 1][:7] == d[:7]:
                continue
            lin.append((d, round(sum(S[k][i][1] for k in ks) / 1e3, 1), round(sum(S[k][j][0] for k in ks for j, dd in enumerate(datas) if dd[:7] == d[:7]) / 1e3, 1)))
        diag.append(f'{c} fim do mês: PL bi, fluxo do mês bi: {lin}')
    open(DIAG, 'w').write('\n'.join(diag) + '\n')
    print('\n'.join(diag))


if __name__ == '__main__':
    main()
