"""Detentores de debêntures: quanto cada fundo carrega de cada papel, pela carteira mensal (CDA) da CVM.

Lê os últimos meses de dados.cvm.gov.br/dados/FI/DOC/CDA/DADOS/cda_fi_AAAAMM.zip e guarda, para o mês de
referência (o mais recente com entrega praticamente completa) e o mês anterior, a posição de cada fundo em
cada debênture (BLC_4 e arquivo fie; BLC_6 só tem o CNPJ do emissor). Posições sigilosas (CONFID) não dizem o
papel: entram só no total sigiloso de cada fundo.
Saída: dados/holders.json e dados/holders_hist.json.gz (as mesmas posições mês a mês, 13 meses até a referência,
com a parte da variação que veio de compra e venda; refeito quando a referência muda).
"""
import csv, gzip, io, json, os, re, statistics, sys, time, zipfile, datetime, collections, urllib.request
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
import fundos as fx  # nomes comerciais de gestores e fundos, cadastro

csv.field_size_limit(sys.maxsize)
BASE = 'https://dados.cvm.gov.br/dados/FI/DOC/CDA/DADOS/'
OUT = 'dados/holders.json'
HIST, HIST_V, HIST_N = 'dados/holders_hist.json.gz', 2, 13  # arquivo, versão do formato, nº de meses
MIN = 0.1  # posições abaixo de R$ 100 mil nos dois meses entram somadas por papel
dig = fx.dig
R_FIP = re.compile(r'\bFIP\b|PARTICIPAC')  # entregam a carteira só em alguns meses do ano


def gestores(diag):
    """cnpj da classe/fundo -> (nome curto do gestor, categoria inc/nor)"""
    z = zipfile.ZipFile(io.BytesIO(fx.get(fx.BASE + 'CAD/DADOS/registro_fundo_classe.zip')))
    rd = lambda n: csv.DictReader(io.StringIO(z.read(n).decode('latin-1')), delimiter=';')
    fundos = {r['ID_Registro_Fundo']: r for r in rd('registro_fundo.csv')}
    g = {}
    for c in rd('registro_classe.csv'):
        f = fundos.get(c['ID_Registro_Fundo'], {})
        g[dig(c['CNPJ_Classe'])] = fx.gestor_curto(f.get('Gestor', ''))
    for f in fundos.values():
        g.setdefault(dig(f['CNPJ_Fundo']), fx.gestor_curto(f.get('Gestor', '')))
    try:
        for r in csv.DictReader(io.StringIO(fx.get(fx.BASE + 'CAD/DADOS/cad_fi.csv').decode('latin-1')), delimiter=';'):
            g.setdefault(dig(r.get('CNPJ_FUNDO')), fx.gestor_curto(r.get('GESTOR', '')))
    except Exception as e:
        diag.append(f'cad_fi falhou: {e}')
    return g


def le_mes(z):
    pos = collections.defaultdict(lambda: [0.0, 0.0])  # (cnpj fundo, código) -> [valor, quantidade]
    nome, pl, sig = {}, {}, collections.Counter()
    for n in z.namelist():
        if not n.endswith('.csv'):
            continue
        with z.open(n) as fh:
            for r in csv.DictReader(io.TextIOWrapper(fh, encoding='latin-1', newline=''), delimiter=';', quoting=csv.QUOTE_NONE):
                cn = dig(r.get('CNPJ_FUNDO_CLASSE'))
                if r.get('DENOM_SOCIAL'):
                    nome[cn] = r['DENOM_SOCIAL']
                if '_PL_' in n:
                    pl[cn] = float(r.get('VL_PATRIM_LIQ') or 0) / 1e6
                    continue
                if r.get('TP_APLIC') != 'Debêntures' and not (r.get('TP_ATIVO') or '').startswith('Debênture'):
                    continue
                v = float(r.get('VL_MERC_POS_FINAL') or 0) / 1e6
                if 'CONFID' in n:
                    sig[cn] += v
                    continue
                cod = (r.get('CD_ATIVO') or '').strip().upper()
                if not cod:
                    e = dig(r.get('CPF_CNPJ_EMISSOR'))
                    cod = 'CNPJ:' + e if e else ''
                if not cod:
                    continue
                p = pos[(cn, cod)]
                p[0] += v
                p[1] += float(r.get('QT_POS_FINAL') or 0)
    return dict(pos), nome, pl, sig


def carrega(m):
    return le_mes(zipfile.ZipFile(io.BytesIO(fx.get(BASE + f'cda_fi_{m}.zip', timeout=900))))


def carrega_varios(meses):
    with ProcessPoolExecutor(3) as ex:
        return dict(zip(meses, ex.map(carrega, meses)))


def fluxo(a, b):
    """Parte da variação de b para a ([valor, qtd]) que veio de mudança na quantidade; o resto é preço, juros e amortização."""
    if b[0] <= 0 or a[0] <= 0:
        return a[0] - b[0]  # entrou ou saiu do papel
    if a[1] <= 0 or b[1] <= 0 or a[1] == b[1]:
        return 0.0
    if not .5 <= (a[0] / a[1]) / (b[0] / b[1]) <= 2:
        return 0.0  # desdobramento ou quantidade informada em outra unidade
    return (a[1] - b[1]) * a[0] / a[1]


def historico(dados, todos, ref, G, diag):
    """Grava HIST. dados: meses já lidos; os mais antigos só são baixados quando é preciso refazer o arquivo."""
    meses = [m for m in todos if m <= ref][-HIST_N:]
    total = lambda m: sum(v[0] for v in dados[m][0].values())
    if os.path.exists(HIST):
        h = json.load(gzip.open(HIST, 'rt'))
        if h.get('v') == HIST_V and h['M'] == meses and all(abs(total(m) / 1e3 / h['T'][m] - 1) < .005 for m in meses if m in dados):
            diag.append(f'histórico: sem mudança ({meses[0]} a {meses[-1]})')
            return
    dados.update(carrega_varios([m for m in meses if m not in dados]))
    n = len(meses)
    serie = collections.defaultdict(lambda: [(0.0, 0.0)] * n)
    for i, m in enumerate(meses):
        for k, (v, q) in dados[m][0].items():
            serie[k][i] = (v, q)
    # mês sem carteira do fundo (não entregou, ou está toda em sigilo): repete a última conhecida, senão a falta
    # pareceria venda seguida de recompra. Fora do intervalo entre a primeira e a última entrega o fundo não existia
    # ou acabou, menos os FIPs, que entregam só em alguns meses do ano: a primeira carteira vale para trás e os que
    # não entregaram o mês de referência ficam de fora
    com = [{cn for cn, _ in dados[m][0]} for m in meses]
    entregou = [{c for c in set(dados[m][1]) | set(dados[m][2]) if c in com[i] or not dados[m][3].get(c)} for i, m in enumerate(meses)]
    nome = {}
    for m in meses:
        nome.update(dados[m][1])
    fonte, fora = {}, set()  # fundo -> mês de onde vem a carteira de cada mês (None = sem posição)
    for cn in set().union(*com):
        e = [cn in x for x in entregou]
        pri, ult = e.index(True), n - 1 - e[::-1].index(True)
        fip = bool(R_FIP.search(fx.sem_acento(nome.get(cn, ''))))
        if fip and ult < n - 1:
            fora.add(cn)
        f, u = [], pri if fip else None
        for i in range(n):
            u = i if e[i] else u if i <= ult else None
            f.append(u)
        fonte[cn] = f
    cods, cidx, fundos, fidx, gl, gidx, linhas, peq, rep = [], {}, [], {}, [], {}, [], {}, 0
    for (cn, cod), s in sorted(serie.items(), key=lambda x: (x[0][1], x[0][0])):
        if cn in fora:
            continue
        f = fonte[cn]
        rep += sum(1 for i in range(n) if f[i] is not None and f[i] != i and s[f[i]][0] > 0)
        s = [s[j] if j is not None else (0.0, 0.0) for j in f]
        if max(v for v, _ in s) < 0.0005:
            continue
        val = [v for v, _ in s]
        flx = [0.0] + [fluxo(s[i], s[i - 1]) for i in range(1, n)]
        if cod not in cidx:
            cidx[cod] = len(cods); cods.append(cod)
        if max(val) < MIN:
            q = peq.setdefault(cod, [[0.0] * n, [0.0] * n])
            for i in range(n):
                q[0][i] += val[i]; q[1][i] += flx[i]
            continue
        if cn not in fidx:
            gn = G.get(cn) or 'Gestor não informado'
            if gn not in gidx:
                gidx[gn] = len(gl); gl.append(gn)
            nm = fx.nome_fundo(nome.get(cn) or cn)
            fidx[cn] = len(fundos)
            fundos.append([nm, gidx[gn], cn, 'inc' if fx.R_INC.search(fx.sem_acento(nm)) else 'nor'])
        linhas.append((cidx[cod], fidx[cn], val, flx))
    linhas += [(cidx[c], -1, v, f) for c, (v, f) in peq.items()]
    # formato: posições em R$ mil. V0 = primeiro mês; X = compras menos vendas de cada mês; k = variação de preço do papel
    # no mês (milionésimos); R = o que falta: V[i] = piso((V[i-1]·k + 500000) / 1e6) + X[i] + R[i]. Fica com menos da
    # metade do tamanho de gravar V inteiro
    linhas.sort(key=lambda l: (l[0], l[1]))
    mil = lambda x: round(x * 1e3)
    V, X = ([[mil(l[c][i]) for l in linhas] for i in range(n)] for c in (2, 3))
    k, R = [], []
    for i in range(1, n):
        rz = collections.defaultdict(list)
        for j, l in enumerate(linhas):
            if V[i - 1][j] > 500 and V[i][j] > 500:
                rz[l[0]].append((V[i][j] - X[i][j]) / V[i - 1][j])
        ki = [round(statistics.median(rz[c]) * 1e6) if rz[c] else 1000000 for c in range(len(cods))]
        k.append(ki)
        R.append([V[i][j] - X[i][j] - (V[i - 1][j] * ki[l[0]] + 500000) // 1000000 for j, l in enumerate(linhas)])
    out = {'v': HIST_V, 'M': meses, 'T': {m: round(total(m) / 1e3, 3) for m in meses}, 'C': cods, 'G': gl, 'F': fundos,
           'p': [l[0] for l in linhas], 'f': [l[1] for l in linhas], 'V0': V[0], 'X': X[1:], 'k': k, 'R': R}
    with open(HIST, 'wb') as fh:
        fh.write(gzip.compress(json.dumps(out, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0))
    diag.append(f'histórico {meses[0]} a {meses[-1]}: {len(linhas)} posições, {len(fundos)} fundos, {len(cods)} papéis, {rep} posições repetidas por falta de entrega, {len(fora)} FIPs sem entrega no mês de referência, tamanho {os.path.getsize(HIST)}')
    for i, m in enumerate(meses):
        diag.append(f'  {m}: R$ {sum(l[2][i] for l in linhas)/1e3:.1f} bi, compras menos vendas R$ {sum(l[3][i] for l in linhas)/1e3:.1f} bi, {len(entregou[i])} fundos')


def main():
    diag = []
    idx = fx.get(BASE).decode('latin-1')
    todos = sorted(set(re.findall(r'cda_fi_(\d{6})\.zip', idx)))
    meses = todos[-7:]
    dados = carrega_varios(meses)
    for m in meses:
        diag.append(f'{m}: {len(dados[m][2])} fundos com PL, {len(dados[m][0])} posições em debêntures, identificado R$ {sum(v[0] for v in dados[m][0].values())/1e3:.1f} bi, sigiloso R$ {sum(dados[m][3].values())/1e3:.1f} bi')
    # referência: mês mais recente com pelo menos 90% dos fundos do mês anterior
    # referência: mês mais recente com menos de 5% das debêntures sob sigilo (a CVM abre as posições sigilosas
    # depois de ~90 dias; meses recentes chegam a ter 60% em sigilo) e entrega completa
    ref = meses[0]
    for m in meses:
        idt = sum(v[0] for v in dados[m][0].values()); sg = sum(dados[m][3].values())
        if sg < .05 * (idt + sg) and len(dados[m][2]) >= .9 * max(len(dados[x][2]) for x in meses):
            ref = m
    recente = meses[-1]
    ant = meses[meses.index(ref) - 1] if meses.index(ref) > 0 else None
    diag.append(f'referência {ref}, anterior {ant}')
    G = gestores(diag)
    cad = json.load(open('dados/deb_cadastro.json'))['d']
    pr, nr, plr, sr = dados[ref]
    pa = dados[ant][0] if ant else {}
    na = dados[ant][1] if ant else {}
    chaves = set(pr) | set(pa)
    fundos, fidx, cods, cidx, gidx, gl = [], {}, [], {}, {}, []
    P = []
    peq = collections.defaultdict(lambda: [0.0, 0.0, 0])  # papel -> soma das posições pequenas
    for (cn, cod) in sorted(chaves):
        a = pr.get((cn, cod), [0, 0])
        b = pa.get((cn, cod), [0, 0])
        if a[0] < 0.0005 and b[0] < 0.0005:
            continue
        if a[0] < MIN and b[0] < MIN:
            pq = peq[cod]; pq[0] += a[0]; pq[1] += b[0]; pq[2] += 1
            continue
        if cn not in fidx:
            gn = G.get(cn) or 'Gestor não informado'
            if gn not in gidx:
                gidx[gn] = len(gl); gl.append(gn)
            nm = fx.nome_fundo(nr.get(cn) or na.get(cn) or cn)
            fidx[cn] = len(fundos)
            fundos.append([nm, gidx[gn], cn, round(plr.get(cn, 0), 2), 'inc' if fx.R_INC.search(fx.sem_acento(nm)) else 'nor', round(sr.get(cn, 0), 2)])
        if cod not in cidx:
            cidx[cod] = len(cods); cods.append(cod)
        P.append([cidx[cod], fidx[cn], round(a[0], 4), round(b[0], 4), round(a[1])])
    for cod, (x, y, n) in peq.items():
        if cod not in cidx:
            cidx[cod] = len(cods); cods.append(cod)
        P.append([cidx[cod], -1, round(x, 4), round(y, 4), n])
    semcad =  sum(1 for c in cods if not c.startswith('CNPJ:') and c not in cad)
    diag.append(f'fundos {len(fundos)}, gestores {len(gl)}, papéis {len(cods)} (sem cadastro SND: {semcad}), posições {len(P)}')
    tot = sum(p[2] for p in P)
    diag.append(f'total em debêntures (identificado) R$ {tot/1e3:.2f} bi; sigiloso R$ {sum(sr.values())/1e3:.2f} bi')
    out = {'gen': datetime.datetime.utcnow().isoformat(timespec='seconds') + 'Z', 'ref': ref, 'ant': ant,
           'Fcols': ['nome', 'gestor', 'cnpj', 'pl', 'tipo', 'sigiloso'], 'F': fundos, 'G': gl, 'C': cods,
           'Pcols': ['papel', 'fundo (-1 = posições pequenas somadas)', 'valor', 'valor_ant', 'qtd (ou nº de posições somadas)'], 'P': P,
           'recente': recente, 'sigilo': {m: [round(sum(v[0] for v in dados[m][0].values()) / 1e3, 2), round(sum(dados[m][3].values()) / 1e3, 2)] for m in meses}}
    json.dump(out, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    diag.append(f'tamanho {os.path.getsize(OUT)}')
    historico(dados, todos, ref, G, diag)
    open('dados/holders_diag.txt', 'w').write('\n'.join(diag) + '\n')
    print('\n'.join(diag))


if __name__ == '__main__':
    main()
