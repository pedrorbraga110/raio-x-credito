"""Ativos bancários nos fundos: LF, LF subordinada, CDB/RDB, DPGE e letras isentas, pela carteira mensal (CDA) da CVM.

Lê dados.cvm.gov.br/dados/FI/DOC/CDA/DADOS/cda_fi_AAAAMM.zip (bloco 5: depósitos a prazo e outros títulos de
instituição financeira). Guarda:
- série mensal (desde jan/2025) por banco emissor, tipo e indexador, incremental em dados/bancarios_hist.json.gz;
- para o mês de referência (o mais recente com quase nada em sigilo) e o anterior, as posições por fundo,
  banco, tipo, indexador e ano de vencimento.
Posições sigilosas (CONFID) só dizem o tipo de aplicação: entram no total sigiloso.
Saída: dados/bancarios.json
"""
import csv, io, json, gzip, os, re, sys, zipfile, datetime, collections
sys.path.insert(0, os.path.dirname(__file__))
import fundos as fx

csv.field_size_limit(sys.maxsize)
BASE = 'https://dados.cvm.gov.br/dados/FI/DOC/CDA/DADOS/'
OUT, HIST, DIAG = 'dados/bancarios.json', 'dados/bancarios_hist.json.gz', 'dados/bancarios_diag.txt'
INICIO = 202501
MIN = 0.1  # posições abaixo de R$ 100 mil nos dois meses entram somadas por banco e tipo
dig, sa = fx.dig, fx.sem_acento
TIPOS = ['LF', 'LF subordinada', 'CDB/RDB', 'DPGE', 'LCI/LCA', 'Outros']  # a CVM não separa LF subordinada da sênior no TP_ATIVO (fica vazia)
IXS = ['% CDI', 'CDI+', 'IPCA+', 'Pré', 'Outro ou não informado']


def tipo(aplic, ativo):
    a, p = sa(ativo), sa(aplic)
    if re.match(r'LCI|LCA|LIG\b', a):
        return 4
    if not p.startswith('DEPOSITOS A PRAZO'):  # fora do bloco 5 (ex.: certificado de depósito de ações)
        return None
    if a.startswith('LETRA FINANCEIRA') or re.match(r'LF\b|LFS', a):
        return 1 if re.search(r'SUBORD|\bLFS|NIVEL|PERPET|COMPLEMENTAR', a) else 0
    if re.match(r'CDB|RDB', a):
        return 2
    if 'DPGE' in a or 'GARANTIA ESPECIAL' in a:
        return 3
    return 5


def num(s):
    try:
        return float((s or '').replace(',', '.') or 0)
    except ValueError:
        return 0.0


def indexador(r, cnt):
    ds = sa(r.get('DS_INDEXADOR_POSFX') or r.get('CD_INDEXADOR_POSFX') or '')
    pi, cp, pre = num(r.get('PR_INDEXADOR_POSFX')), num(r.get('PR_CUPOM_POSFX')), num(r.get('PR_TAXA_PREFX'))
    cnt[(ds, 'pi>0' if pi else '', 'cp>0' if cp else '', 'pre>0' if pre else '')] += 1
    ok = lambda t, a, b: t if a <= t <= b else 0  # taxa fora da faixa plausível não entra na média
    if 'IPCA' in ds or 'IPC-A' in ds:
        return 2, ok(cp, 0.01, 25)
    if 'DI' in ds or 'SELIC' in ds:
        if cp and (not pi or abs(pi - 100) < 1e-6):
            return 1, ok(cp, 0.01, 10)
        return 0, ok(pi or 100, 50, 250)
    if 'PREFIX' in ds or (not ds and pre):
        return 3, ok(pre or cp, 1, 40)
    return 4, 0


RAIZ = {'00000000': 'Banco do Brasil', '38486817': 'BDMG', '60872504': 'Itaú', '60701190': 'Itaú', '00360305': 'Caixa', '30306294': 'BTG Pactual',
        '60746948': 'Bradesco', '90400888': 'Santander', '37679449': 'Mercado Pago', '10664513': 'Agibank', '08357240': 'Carrefour (CSF)'}


def banco_nome(nm):
    s = re.sub(r'\bBCO\b', 'BANCO', sa(nm))
    for k, v in [('ITAU', 'Itaú'), ('BRADESCO', 'Bradesco'), ('SANTANDER', 'Santander'), ('BANCO DO BRASIL', 'Banco do Brasil'),
                 ('CAIXA ECONOMICA', 'Caixa'), ('BTG PACTU', 'BTG Pactual'), ('AGIPLAN', 'Agibank'), ('MERCADO CREDITO', 'Mercado Pago'), ('MERCADO PAGO', 'Mercado Pago'),
                 ('RCI BRASIL', 'RCI (Renault)'), ('STONE', 'Stone'), ('PARANA BANCO', 'Paraná Banco'), ('FIDIS', 'Fidis (Stellantis)'),
                 ('BR PARTNERS', 'BR Partners'), ('SCOTIABANK', 'Scotiabank'), ('DEUTSCHE', 'Deutsche Bank'), ('HAITONG', 'Haitong'),
                 ('GOLDMAN', 'Goldman Sachs'), ('YAMAHA', 'Yamaha'), ('TRATON', 'Traton'), ('CCB BRASIL', 'CCB Brasil'),
                 ('CONCORDIA', 'Concórdia'), ('BANCO CSF', 'Carrefour (CSF)'), ('ITAU', 'Itaú'), ('SAFRA', 'Safra'), ('BANCO XP', 'XP'), ('XP INVEST', 'XP'),
                 ('BANCO VOTORANTIM', 'BV'), ('BANCO BV', 'BV'), ('DAYCOVAL', 'Daycoval'), ('ABC BRASIL', 'ABC Brasil'), ('ABC-BRASIL', 'ABC Brasil'),
                 ('PINE', 'Pine'), ('BMG', 'BMG'), ('BANCO INTER', 'Inter'), ('BANCO PAN', 'Pan'), ('SOFISA', 'Sofisa'),
                 ('MERCANTIL DO BRASIL', 'Mercantil'), ('BRB', 'BRB'), ('BANCO DE BRASILIA', 'BRB'), ('BANRISUL', 'Banrisul'),
                 ('ESTADO DO RIO GRANDE DO SUL', 'Banrisul'), ('BANCO DO NORDESTE', 'BNB'), ('SICREDI', 'Sicredi'), ('SICOOB', 'Sicoob'),
                 ('BANCOOB', 'Sicoob'), ('BANCO ORIGINAL', 'Original'), ('BANCO C6', 'C6 Bank'), ('C6 BANK', 'C6 Bank'),
                 ('MODAL', 'Modal'), ('BANCO MASTER', 'Master'), ('AGIBANK', 'Agibank'), ('BANCO FIBRA', 'Fibra'),
                 ('RABOBANK', 'Rabobank'), ('CITIBANK', 'Citi'), ('MORGAN', 'J.P. Morgan'), ('BNP PARIBAS', 'BNP Paribas'),
                 ('CREDIT AGRICOLE', 'Crédit Agricole'), ('BOCOM', 'Bocom BBM'), ('BANCO PAULISTA', 'Banco Paulista'),
                 ('RENDIMENTO', 'Rendimento'), ('BANCO INDUSTRIAL', 'Banco Industrial'), ('TRIANGULO', 'Tribanco'),
                 ('TRIBANCO', 'Tribanco'), ('JOHN DEERE', 'John Deere'), ('TOYOTA', 'Toyota'), ('VOLKSWAGEN', 'Volkswagen'),
                 ('MERCEDES', 'Mercedes-Benz'), ('RANDON', 'Randon'), ('CNH ', 'CNH'), ('CATERPILLAR', 'Caterpillar'),
                 ('BNDES', 'BNDES'), ('DESENVOLVIMENTO ECONOMICO E SOCIAL', 'BNDES'), ('OMNI', 'Omni'), ('SEMEAR', 'Semear'),
                 ('ARBI', 'Arbi'), ('OURINVEST', 'Ourinvest'), ('ANDBANK', 'Andbank'), ('GENIAL', 'Genial'), ('BARI', 'Bari'),
                 ('NU FINANCEIRA', 'Nubank'), ('NU PAGAMENTOS', 'Nubank'), ('NUBANK', 'Nubank'), ('PICPAY', 'PicPay'), ('DIGIO', 'Digio'),
                 ('BS2', 'BS2'), ('TOPAZIO', 'Topázio'), ('STELLANTIS', 'Stellantis'), ('BANCO ALFA', 'Alfa'), ('LUSO', 'Luso Brasileiro'),
                 ('BANESTES', 'Banestes'), ('BANPARA', 'Banpará'), ('BANCO DA AMAZONIA', 'Banco da Amazônia'), ('BANESE', 'Banese'),
                 ('CREFISA', 'Crefisa'), ('BANCO VOITER', 'Voiter'), ('BANCO SICREDI', 'Sicredi'), ('HSBC', 'HSBC'), ('UBS', 'UBS BB'),
                 ('CREDIT SUISSE', 'Credit Suisse'), ('BANCO GM', 'Banco GM'), ('BANCO HONDA', 'Honda'), ('PORTO SEGURO', 'Porto Bank'),
                 ('PORTOSEG', 'Porto Bank'), ('BANCO BARI', 'Bari'), ('NEON', 'Neon'), ('MIRAE', 'Mirae'), ('SCANIA', 'Scania'),
                 ('VOLVO', 'Volvo'), ('BANCO CNH', 'CNH'), ('SOCIETE GENERALE', 'Société Générale'), ('BANCO KDB', 'KDB'),
                 ('DE LAGE LANDEN', 'DLL'), ('BANCO RODOBENS', 'Rodobens'), ('BANCO SEMEAR', 'Semear'), ('BANCO BOCOM', 'Bocom BBM'),
                 ('BANCO RIBEIRAO PRETO', 'BRP'), ('BANCO DIGIMAIS', 'Digimais'), ('BANCO CARREFOUR', 'Carrefour'), ('BANCO CEDULA', 'Cédula'),
                 ('MONEYCORP', 'Moneycorp'), ('BANCO LETSBANK', 'Letsbank'), ('BANCO CAPITAL', 'Banco Capital'), ('BANCO SISTEMA', 'Sistema'),
                 ('BANCO CLASSICO', 'Clássico'), ('BANCO INBURSA', 'Inbursa'), ('BANCO SUMITOMO', 'Sumitomo Mitsui'), ('MUFG', 'MUFG'),
                 ('BANCO MIZUHO', 'Mizuho'), ('BANCO BRADESCARD', 'Bradesco'), ('BANCO AFINZ', 'Afinz'), ('BANCO SAFRA', 'Safra')]:
        if k in s:
            return v
    s = re.sub(r'\b(S\.?\s?/?A\.?|SA|LTDA\.?|MULTIPLO|COMERCIAL|DE INVESTIMENTO|CREDITO FINANCIAMENTO E INVESTIMENTO|SOCIEDADE)\b', ' ', s)
    s = re.sub(r'^BANCO\s+', '', re.sub(r'\s+', ' ', s).strip(' -.,'))
    w = s.split()
    while len(w) > 1 and w[-1].strip('.,') in {'S', 'D', 'DO', 'DE', 'DA', 'E', 'IN', 'BAN', 'BANC', 'BANCO', 'BRAS', 'BRASI', 'FINAN', 'SO', 'CR'}:
        w.pop()
    low = {'DO', 'DE', 'DA', 'DOS', 'DAS', 'E'}
    return ' '.join(x.lower() if x in low and i else x.capitalize() if len(x) > 3 else x for i, x in enumerate(w)) or (nm or '').title()


def le_mes(z, diag, cnt=None):
    """{(fundo, raiz emissor, tipo, ix, ano venc): [valor, qtd, soma taxa*valor]}, nomes, PL, sigiloso, nome do emissor."""
    pos = collections.defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
    nome, pl, sig, emn = {}, {}, collections.Counter(), collections.defaultdict(collections.Counter)
    for n in z.namelist():
        if not n.endswith('.csv'):
            continue
        with z.open(n) as fh:
            rd = csv.DictReader(io.TextIOWrapper(fh, encoding='latin-1', newline=''), delimiter=';', quoting=csv.QUOTE_NONE)
            if cnt is not None and 'BLC_5' in n:
                diag.append(f'colunas {n}: {rd.fieldnames}')
            for r in rd:
                cn = dig(r.get('CNPJ_FUNDO_CLASSE') or r.get('CNPJ_FUNDO'))
                if r.get('DENOM_SOCIAL'):
                    nome[cn] = r['DENOM_SOCIAL']
                if '_PL_' in n:
                    pl[cn] = num(r.get('VL_PATRIM_LIQ')) / 1e6
                    continue
                t = tipo(r.get('TP_APLIC'), r.get('TP_ATIVO'))
                if t is None:
                    continue
                v = num(r.get('VL_MERC_POS_FINAL')) / 1e6
                if 'CONFID' in n:
                    sig[cn] += v
                    continue
                if cnt is not None:
                    if len(cnt['tp']) < 3 and not cnt.get('amostra' + n):
                        cnt['amostra' + n] = 1; diag.append(f'amostra {n}: {dict(r)}')
                    cnt['tp'][(r.get('TP_APLIC'), r.get('TP_ATIVO'), TIPOS[t])] += v
                ix, tx = indexador(r, cnt['ix'] if cnt is not None else collections.Counter())
                ec = dig(r.get('CNPJ_EMISSOR') or r.get('CPF_CNPJ_EMISSOR'))
                en = (r.get('EMISSOR') or r.get('NM_EMISSOR') or '').strip()
                raiz = ec[:8] if len(ec) >= 8 else ('N:' + sa(en)[:30] if en else 'N:SEM EMISSOR')
                if en:
                    emn[raiz][en] += v
                dv = re.sub(r'\D', '', (r.get('DT_VENC') or '').strip()[:7])
                ano = int(dv) if len(dv) == 6 else 0  # aaaamm do vencimento
                p = pos[(cn, raiz, t, ix, ano)]
                p[0] += v; p[1] += num(r.get('QT_POS_FINAL'))
                if tx:
                    p[2] += tx * v; p[3] += v
    return pos, nome, pl, sig, emn


def main():
    diag = []
    idx = fx.get(BASE).decode('latin-1')
    mens = sorted(set(int(m) for m in re.findall(r'cda_fi_(\d{6})\.zip', idx) if int(m) >= INICIO))
    hist = {'m': {}, 'bn': {}}
    if os.path.exists(HIST):
        hist = json.load(gzip.open(HIST, 'rt'))
    ref_cand = mens[-7:]
    det = {}
    for m in mens:
        if str(m) in hist['m'] and m not in ref_cand:
            continue
        try:
            z = zipfile.ZipFile(io.BytesIO(fx.get(BASE + f'cda_fi_{m}.zip', timeout=900)))
        except Exception as e:
            diag.append(f'{m}: falhou {e}')
            continue
        cnt = {'tp': collections.Counter(), 'ix': collections.Counter()} if m == mens[-1] or m == ref_cand[0] else None
        pos, nome, pl, sig, emn = le_mes(z, diag, cnt)
        for raiz, c in emn.items():
            hist['bn'].setdefault(raiz, {})
            for k, v in c.items():
                hist['bn'][raiz][k] = round(hist['bn'][raiz].get(k, 0) + v, 2)
        ag = collections.Counter()
        for (cn, raiz, t, ix, ano), p in pos.items():
            ag[(raiz, t, ix)] += p[0]
        hist['m'][str(m)] = {'s': round(sum(sig.values()), 2), 'a': [[r, t, i, round(v, 2)] for (r, t, i), v in ag.items() if abs(v) >= 0.005]}
        idt = sum(p[0] for p in pos.values())
        diag.append(f'{m}: {len(pl)} fundos com PL, {len(pos)} posições bancárias, identificado R$ {idt/1e3:.1f} bi, sigiloso R$ {sum(sig.values())/1e3:.1f} bi')
        if m in ref_cand:
            det[m] = (pos, nome, pl, sig)
        if cnt:
            diag.append(f'tipos em {m} (R$ bi):')
            diag += [f'  {k} {v/1e3:.2f}' for k, v in cnt['tp'].most_common(40)]
            diag.append(f'indexadores em {m} (linhas):')
            diag += [f'  {k} {v}' for k, v in cnt['ix'].most_common(40)]
    # referência: mais recente com < 5% em sigilo e entrega completa
    ok = [m for m in ref_cand if m in det]
    nf = {m: len(det[m][2]) for m in ok}
    ref = ok[0]
    for m in ok:
        idt = sum(p[0] for p in det[m][0].values()); sg = sum(det[m][3].values())
        if sg < .05 * (idt + sg) and nf[m] >= .9 * max(nf.values()):
            ref = m
    ant = ok[ok.index(ref) - 1] if ok.index(ref) > 0 else None
    diag.append(f'referência {ref}, anterior {ant}')
    # nomes dos bancos (nome mais frequente por raiz de CNPJ, depois nome comercial)
    BN = {r: RAIZ.get(r) or (banco_nome(max(c, key=c.get)) if c else 'Emissor não informado') for r, c in hist['bn'].items()}
    for r in list(hist['bn']):
        if r.startswith('N:SEM'):
            BN[r] = 'Emissor não informado'
    G = gestores(diag)
    pr, nr, plr, sr = det[ref]
    pa, na = (det[ant][0], det[ant][1]) if ant else ({}, {})
    bancos, bidx, fundos, fidx, gl, gidx, P = [], {}, [], {}, [], {}, []
    def bi(raiz):  # bancos com o mesmo nome comercial (ex.: Itaú Unibanco e Itaú Holding) viram um só
        nm = BN.get(raiz, raiz)
        if nm not in bidx:
            bidx[nm] = len(bancos); bancos.append([nm, ''])
        b = bancos[bidx[nm]]
        if not raiz.startswith('N:') and raiz not in b[1].split(','):
            b[1] = ','.join(x for x in (b[1], raiz) if x)
        return bidx[nm]
    peq = collections.defaultdict(lambda: [0.0, 0.0, 0.0, 0, 0.0])
    for k in sorted(set(pr) | set(pa)):
        cn, raiz, t, ix, ano = k
        a, b = pr.get(k, [0, 0, 0, 0]), pa.get(k, [0, 0, 0, 0])
        if abs(a[0]) < 0.0005 and abs(b[0]) < 0.0005:
            continue
        tx = round(a[2] / a[3], 2) if a[3] > 0 else (round(b[2] / b[3], 2) if b[3] > 0 else 0)
        if a[0] < MIN and b[0] < MIN:
            q = peq[(raiz, t, ix, ano)]; q[0] += a[0]; q[1] += b[0]; q[2] += a[2]; q[3] += 1; q[4] += a[3]
            continue
        if cn not in fidx:
            gn = G.get(cn) or 'Gestor não informado'
            if gn not in gidx:
                gidx[gn] = len(gl); gl.append(gn)
            fidx[cn] = len(fundos)
            fundos.append([fx.nome_fundo(nr.get(cn) or na.get(cn) or cn), gidx[gn], cn, round(plr.get(cn, 0), 2), round(sr.get(cn, 0), 2)])
        P.append([bi(raiz), t, ix, ano, fidx[cn], round(a[0], 4), round(b[0], 4), tx])
    for (raiz, t, ix, ano), (x, y, s, n, w) in peq.items():
        P.append([bi(raiz), t, ix, ano, -1, round(x, 4), round(y, 4), round(s / w, 2) if w > 0 else 0, n])
    # série mensal
    meses = sorted(hist['m'])
    S = []
    for m in meses:
        for raiz, t, i, v in hist['m'][m]['a']:
            S.append([meses.index(m), bi(raiz), t, i, v])
    tot = sum(p[5] for p in P)
    diag.append(f'bancos {len(bancos)}, fundos {len(fundos)}, gestores {len(gl)}, posições {len(P)}; total R$ {tot/1e3:.2f} bi')
    top = collections.Counter()
    for p in P:
        top[bancos[p[0]][0] + ' | ' + bancos[p[0]][1]] += p[5]
    diag.append('maiores bancos (R$ bi):')
    diag += [f'  {k} {v/1e3:.2f}' for k, v in top.most_common(60)]
    out = {'gen': datetime.datetime.utcnow().isoformat(timespec='seconds') + 'Z', 'ref': ref, 'ant': ant, 'recente': ok[-1],
           'T': TIPOS, 'IX': IXS, 'B': bancos, 'G': gl, 'F': fundos,
           'Fcols': ['nome', 'gestor', 'cnpj', 'pl', 'sigiloso bancário'],
           'Pcols': ['banco', 'tipo', 'indexador', 'vencimento aaaamm (0 = sem)', 'fundo (-1 = posições pequenas somadas)', 'valor', 'valor_ant', 'taxa média', '(nº de posições somadas)'],
           'P': P, 'M': [int(m) for m in meses], 'Scols': ['mês', 'banco', 'tipo', 'indexador', 'valor'], 'S': S,
           'sigilo': {m: hist['m'][m]['s'] for m in meses}}
    json.dump(out, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(hist, gzip.open(HIST, 'wt'), ensure_ascii=False, separators=(',', ':'))
    diag.append(f'tamanho {os.path.getsize(OUT)}')
    open(DIAG, 'w').write('\n'.join(diag) + '\n')
    print('\n'.join(diag))


def gestores(diag):
    import holders
    return holders.gestores(diag)


if __name__ == '__main__':
    main()
