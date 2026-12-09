"""Resumo da carteira (CDA) de cada fundo: PL, % em crédito privado e % em cotas de fundos.

Fonte: dados.cvm.gov.br/dados/FI/DOC/CDA (mensal; DADOS/cda_fi_AAAAMM.zip e, para meses antigos, HIST/).
Crédito privado (definição do Pedro): debêntures, LF, CDB (com RDB e DPGE), CRA, CRI, nota comercial e nota promissória.
Posições sigilosas (arquivo CONFID) só trazem o tipo de aplicação: entram Debêntures, Depósitos a prazo de IF e Cotas de Fundos.
Saída incremental: dados/cda_resumo.json.gz {"meses": [...], "f": {cnpj: [aaaamm, pl, cred, cotas, deb, lf, cdb, cra, cri, np]}}
(valores em R$ mi; para cada fundo fica o mês mais recente entregue).
"""
import csv, io, json, gzip, os, re, sys, time, zipfile, datetime, urllib.request, collections

csv.field_size_limit(sys.maxsize)
OUT = 'dados/cda_resumo.json.gz'
UA = {'User-Agent': 'Mozilla/5.0 (raio-x-credito coleta)'}
BASE = 'https://dados.cvm.gov.br/dados/FI/DOC/CDA/'
INICIO = 202401  # meses anteriores não são baixados


def get(url, tries=4, timeout=900):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))


dig = lambda s: re.sub(r'\D', '', s or '')
CAMPOS = ['deb', 'lf', 'cdb', 'cra', 'cri', 'np']


def tipo(aplic, ativo):
    a = (ativo or '').lower()
    if a.startswith('debênture') or aplic == 'Debêntures':
        return 'deb'
    if a == 'letra financeira':
        return 'lf'
    if a.startswith('cdb') or a == 'dpge':
        return 'cdb'
    if a == 'cra':
        return 'cra'
    if 'recebíveis imobiliários' in a:
        return 'cri'
    if a.startswith('nota promissória') or 'nota comercial' in a:
        return 'np'
    return None


def processa(z, diag):
    """Lê um zip da CDA e devolve {aaaamm: {cnpj: [pl, cred, cotas, deb, lf, cdb, cra, cri, np]}}."""
    res = collections.defaultdict(lambda: collections.defaultdict(lambda: [0.0] * 9))
    for n in z.namelist():
        m = re.search(r'(\d{6})\.csv$', n)
        if not m or 'fie' in n:
            continue
        mes = int(m.group(1))
        if mes < INICIO:
            continue
        R = res[mes]
        with z.open(n) as fh:
            for r in csv.DictReader(io.TextIOWrapper(fh, encoding='latin-1', newline=''), delimiter=';', quoting=csv.QUOTE_NONE):
                cn = dig(r.get('CNPJ_FUNDO_CLASSE'))
                if '_PL_' in n:
                    R[cn][0] = float(r.get('VL_PATRIM_LIQ') or 0) / 1e6
                    continue
                v = float(r.get('VL_MERC_POS_FINAL') or 0) / 1e6
                ap = r.get('TP_APLIC') or ''
                if ap == 'Cotas de Fundos':
                    R[cn][2] += v
                    continue
                if 'CONFID' in n:
                    t = 'deb' if ap == 'Debêntures' else 'cdb' if ap.startswith('Depósitos a prazo') else None
                else:
                    t = tipo(ap, r.get('TP_ATIVO'))
                if t:
                    R[cn][1] += v
                    R[cn][3 + CAMPOS.index(t)] += v
    for mes, R in res.items():
        diag.append(f'CDA {mes}: {len(R)} fundos')
    return res


def main():
    diag = []
    old = {'meses': [], 'f': {}}
    if os.path.exists(OUT):
        old = json.load(gzip.open(OUT, 'rt'))
    feitos = set(old['meses'])
    idx = get(BASE + 'DADOS/').decode('latin-1')
    mens = sorted(set(int(m) for m in re.findall(r'cda_fi_(\d{6})\.zip', idx)))
    urls = []
    try:
        hidx = get(BASE + 'DADOS/HIST/').decode('latin-1')
        for a in sorted(set(re.findall(r'href="(cda_fi_\d{4}\.zip)"', hidx))):
            ano = int(a[7:11])
            if ano * 100 + 12 >= INICIO and not all((ano * 100 + k) in feitos or (ano * 100 + k) in mens for k in range(1, 13)):
                urls.append(BASE + 'DADOS/HIST/' + a)
    except Exception as e:
        diag.append(f'HIST: {e}')
    # sempre refaz os 3 meses mais recentes (reentregas)
    for m in mens:
        if m >= INICIO and (m not in feitos or m >= mens[-3]):
            urls.append(BASE + f'DADOS/cda_fi_{m}.zip')
    f = old['f']
    for u in urls:
        try:
            z = zipfile.ZipFile(io.BytesIO(get(u)))
        except Exception as e:
            diag.append(f'falhou {u}: {e}')
            continue
        for mes, R in sorted(processa(z, diag).items()):
            feitos.add(mes)
            for cn, v in R.items():
                if v[0] <= 0:
                    continue
                if cn not in f or f[cn][0] <= mes:
                    f[cn] = [mes] + [round(x, 2) for x in v]
        diag.append(f'ok {u}')
    os.makedirs('dados', exist_ok=True)
    json.dump({'meses': sorted(feitos), 'f': f}, gzip.open(OUT, 'wt'), separators=(',', ':'))
    diag.append(f'fundos com carteira: {len(f)}; meses: {sorted(feitos)}')
    open('dados/cda_diag.txt', 'w').write('\n'.join(diag) + '\n')
    print('\n'.join(diag))


if __name__ == '__main__':
    main()
