"""Juros nos EUA: curva dos Treasuries (nominal e real/TIPS) e SOFR.

Fontes (dados abertos do governo americano, coleta automática permitida):
  - US Treasury, Daily Treasury Par Yield Curve Rates e Daily Treasury Par Real Yield Curve Rates
    (home.treasury.gov, CSV por ano).
  - Federal Reserve Bank of New York, SOFR e médias de 30, 90 e 180 dias (markets.newyorkfed.org, API pública).
    Reserva: FRED (St. Louis Fed), séries SOFR, SOFR30DAYAVG, SOFR90DAYAVG, SOFR180DAYAVG.
Grava dados/curva_eua.json:
  datas = [AAAA-MM-DD]
  ust = {P: [prazo em meses], R: [[% a.a. por prazo] ou null por data]}
  tips = idem (curva real)
  sofr = {S: ['SOFR', 'Média 30 dias', 'Média 90 dias', 'Média 180 dias'], R: [[...] ou null por data]}
"""
import csv, io, json, os, re, sys, urllib.request, datetime as dt

ANO0 = 2020
DESDE = f'{ANO0}-01-01'
OUT = 'dados/curva_eua.json'
TR = ('https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/'
      '{ano}/all?type={tipo}&field_tdr_date_value={ano}&page&_format=csv')
NYF = 'https://markets.newyorkfed.org/api/rates/secured/{s}/search.json?startDate={a}&endDate={b}'
FRED = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}'
UA = {'User-Agent': 'Mozilla/5.0 (raio-x-credito)', 'Accept': '*/*'}
diag = []


def get(url, tries=3):
    err = None
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read().decode('utf-8-sig', 'replace')
        except Exception as e:  # noqa: BLE001
            err = e
    raise err


def num(s):
    try:
        x = float((s or '').strip())
        return x if -5 < x < 50 else None
    except ValueError:
        return None


def data(s):
    s = s.strip()
    if '/' in s:
        m, d, a = s.split('/')
        return f'{a}-{int(m):02d}-{int(d):02d}'
    return s[:10]


def meses(col):
    m = re.match(r'\s*([\d.]+)\s*(mo|month|yr|year)', col, re.I)
    if not m:
        return None
    v = float(m.group(1))
    return round(v * 12) if m.group(2).lower().startswith(('y',)) else round(v, 1)


def tesouro(tipo):
    pos = {}
    hoje = dt.date.today().year
    for ano in range(ANO0, hoje + 1):
        try:
            txt = get(TR.format(ano=ano, tipo=tipo))
        except Exception as e:  # noqa: BLE001
            diag.append(f'{tipo} {ano}: falhou {e}')
            continue
        rd = csv.DictReader(io.StringIO(txt))
        if not rd.fieldnames or 'Date' not in rd.fieldnames:
            diag.append(f'{tipo} {ano}: cabeçalho inesperado {txt[:200]!r}')
            continue
        if ano == hoje:
            diag.append(f'{tipo} cabeçalho: {rd.fieldnames}')
        cols = [(c, meses(c)) for c in rd.fieldnames if c != 'Date']
        n = 0
        for r in rd:
            d = data(r['Date'])
            for c, p in cols:
                if p is None:
                    continue
                x = num(r.get(c))
                if x is not None:
                    pos.setdefault(d, {})[p] = x
            n += 1
        diag.append(f'{tipo} {ano}: {n} dias')
    return pos


def sofr():
    hoje = dt.date.today().isoformat()
    out = {}
    try:
        js = json.loads(get(NYF.format(s='sofr', a=DESDE, b=hoje)))
        for r in js.get('refRates', []):
            x = r.get('percentRate')
            if x is not None:
                out.setdefault(r['effectiveDate'][:10], [None] * 4)[0] = float(x)
        js = json.loads(get(NYF.format(s='sofrai', a=DESDE, b=hoje)))
        for r in js.get('refRates', []):
            v = out.setdefault(r['effectiveDate'][:10], [None] * 4)
            for i, k in ((1, 'average30day'), (2, 'average90day'), (3, 'average180day')):
                if r.get(k) is not None:
                    v[i] = float(r[k])
        diag.append(f'SOFR NY Fed: {len(out)} dias')
    except Exception as e:  # noqa: BLE001
        diag.append(f'SOFR NY Fed falhou ({e}); tentando FRED')
    if len(out) < 100:
        out = {}
        for i, s in enumerate(['SOFR', 'SOFR30DAYAVG', 'SOFR90DAYAVG', 'SOFR180DAYAVG']):
            try:
                rd = csv.reader(io.StringIO(get(FRED.format(s=s))))
                next(rd)
                for d, x in rd:
                    x = num(x)
                    if x is not None and d >= DESDE:
                        out.setdefault(d[:10], [None] * 4)[i] = x
            except Exception as e:  # noqa: BLE001
                diag.append(f'FRED {s} falhou: {e}')
        diag.append(f'SOFR FRED: {len(out)} dias')
    return out


def main():
    ust, tips, sf = tesouro('daily_treasury_yield_curve'), tesouro('daily_treasury_real_yield_curve'), sofr()
    if len(ust) < 100:
        sys.exit('curva dos Treasuries não veio:\n' + '\n'.join(diag))
    datas = sorted(d for d in set(ust) | set(tips) | set(sf) if d >= DESDE)

    def bloco(pos):
        P = sorted({p for v in pos.values() for p in v})
        # prazo que só existe em parte do período (ex.: 1,5 mês desde 2025) entra; null quando falta
        return {'P': P, 'R': [[pos[d].get(p) for p in P] if d in pos else None for d in datas]}

    out = {'gen': dt.datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ'),
           'fonte': 'US Treasury (par yield curve nominal e real) e NY Fed (SOFR)',
           'datas': datas, 'ust': bloco(ust), 'tips': bloco(tips),
           'sofr': {'S': ['SOFR', 'Média 30 dias', 'Média 90 dias', 'Média 180 dias'],
                    'R': [sf.get(d) for d in datas]}}
    json.dump(out, open(OUT, 'w'), separators=(',', ':'))
    u = datas[-1]
    diag.extend([f'datas {len(datas)} ({datas[0]} a {u})',
                 'prazos UST (meses): ' + str(out['ust']['P']), 'prazos TIPS (meses): ' + str(out['tips']['P']),
                 'último dia UST: ' + str(out['ust']['R'][-1]), 'último dia TIPS: ' + str(out['tips']['R'][-1]),
                 'último dia SOFR: ' + str(out['sofr']['R'][-1]), f'tamanho {os.path.getsize(OUT)}'])
    open('dados/curva_eua_diag.txt', 'w').write('\n'.join(diag) + '\n')
    print('\n'.join(diag))


if __name__ == '__main__':
    main()
