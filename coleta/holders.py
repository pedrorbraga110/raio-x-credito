"""Detentores de debêntures: quanto cada fundo carrega de cada papel, pela carteira mensal (CDA) da CVM.

Lê os últimos meses de dados.cvm.gov.br/dados/FI/DOC/CDA/DADOS/cda_fi_AAAAMM.zip e guarda, para o mês de
referência (o mais recente com entrega praticamente completa) e o mês anterior, a posição de cada fundo em
cada debênture (BLC_4 e arquivo fie; BLC_6 só tem o CNPJ do emissor). Posições sigilosas (CONFID) não dizem o
papel: entram só no total sigiloso de cada fundo.
Saída: dados/holders.json
"""
import csv, io, json, os, re, sys, time, zipfile, datetime, collections, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
import fundos as fx  # nomes comerciais de gestores e fundos, cadastro

csv.field_size_limit(sys.maxsize)
BASE = 'https://dados.cvm.gov.br/dados/FI/DOC/CDA/DADOS/'
OUT = 'dados/holders.json'
MIN = 0.1  # posições abaixo de R$ 100 mil nos dois meses entram somadas por papel
dig = fx.dig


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
    return pos, nome, pl, sig


def main():
    diag = []
    idx = fx.get(BASE).decode('latin-1')
    meses = sorted(set(re.findall(r'cda_fi_(\d{6})\.zip', idx)))[-7:]
    dados = {}
    for m in meses:
        z = zipfile.ZipFile(io.BytesIO(fx.get(BASE + f'cda_fi_{m}.zip')))
        dados[m] = le_mes(z)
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
    open('dados/holders_diag.txt', 'w').write('\n'.join(diag) + '\n')
    print('\n'.join(diag))


if __name__ == '__main__':
    main()
