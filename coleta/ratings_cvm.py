"""Monitor de ratings pelos comunicados que as próprias companhias entregam à CVM.

Fonte: dados abertos da CVM (IPE: ipe_cia_aberta_AAAA.zip). Toda companhia aberta
que tem rating alterado costuma publicar um comunicado ao mercado ou fato relevante
("a Fitch elevou o rating ... de AA(bra) para AAA(bra)"). Aqui pegamos esses documentos,
lemos o texto e extraímos agência, nota em escala nacional, ação e perspectiva.

Não usa os sites das agências nem material de research: só o que está no IPE da CVM.
Cobertura: só emissores que são companhias abertas (securitizadoras e cias fechadas ficam fora).

Saída: dados/ratings_cvm.json
  {"gen": ISO, "cols": [...], "r": [[cnpj14, empresa, data, agência, nota, nota_raw, ação, perspectiva, objeto, link, protocolo], ...]}
É incremental: o texto de cada documento fica em dados/ratings_txt.json.gz.
"""
import csv, datetime, gzip, io, json, os, re, sys, unicodedata, zipfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fatos import get, pdf_text  # mesmo download/extração de texto dos fatos relevantes

OUT = 'dados/ratings_cvm.json'
TXT = 'dados/ratings_txt.json.gz'
FATOS_TXT = 'dados/fatos_txt.json.gz'
ANO0 = 2025
COLS = ['cnpj', 'empresa', 'data', 'agencia', 'nota', 'nota_raw', 'acao', 'perspectiva', 'objeto', 'link', 'protocolo']


def sa(s):
    return unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()


ASSUNTO = re.compile(r'rating|classifica\w* de risco|agencia\w* de (?:classifica|rating)|risco de credito|fitch|moody|s&p|standard', re.I)
AG = [('Fitch', re.compile(r'fitch', re.I)), ('S&P', re.compile(r's\s?&\s?p|standard\s*(?:&|and)\s*poor', re.I)),
      ('Moody\'s', re.compile(r'moody', re.I)), ('Austin', re.compile(r'austin rating', re.I)), ('Liberum', re.compile(r'liberum', re.I))]
LET = r'(?:AAA|AA|A|BBB|BB|B|CCC|CC|C|RD|SD|D)(?:\s?[+-](?![\w]))?'
MOO = r'(?:Aaa|Aa[123]|A[123]|Baa[123]|Ba[123]|B[123]|Caa[123]|Ca)'
# só escala nacional: AA(bra), brAA, AA.br, Aa1.br (com os espaços que o PDF às vezes põe)
NAC = re.compile(r'(?<![\w])(?:' + LET + r'\s?\(\s?(?i:bra)\s?\)|(?i:br)\s?' + LET + r'(?![\w+-])|(?:' + LET + '|' + MOO + r')\s?\.\s?(?i:br)\b)')
ACAO = [('elevou', r'elev|upgrade|melhor'), ('rebaixou', r'rebaix|downgrade|reduz'), ('atribuiu', r'atribu|assign|conced'),
        ('afirmou', r'afirm|reafirm|mant'), ('revisou', r'revis|alter')]
PERSP = [('negativa', r'negativ'), ('positiva', r'positiv'), ('estável', r'est[aá]vel|stable'), ('em observação', r'observa[cç]|watch')]


MOODY = {'aaa': 'AAA', 'aa1': 'AA+', 'aa2': 'AA', 'aa3': 'AA-', 'a1': 'A+', 'a2': 'A', 'a3': 'A-', 'baa1': 'BBB+', 'baa2': 'BBB', 'baa3': 'BBB-',
         'ba1': 'BB+', 'ba2': 'BB', 'ba3': 'BB-', 'b1': 'B+', 'b2': 'B', 'b3': 'B-', 'caa1': 'CCC+', 'caa2': 'CCC', 'caa3': 'CCC-', 'ca': 'CC'}


def nota(raw):
    """'AA+(bra)', 'brAA+', 'AA.br', 'Aa1.br' -> escala S&P ('AA+'); mesma regra do build_deb.py."""
    t = re.sub(r'(?i)\(bra\)|\.br$|^br', '', limpa(raw))
    if t.lower() in MOODY and (re.search(r'\d', t) or t in ('Aaa', 'Ca')):
        return MOODY[t.lower()]
    return t.upper() if re.fullmatch(LET, t.upper()) else None


def limpa(raw):
    return re.sub(r'\s+', '', raw)


def _um(t, ag):
    toks = list(NAC.finditer(t))
    if not toks:
        return None
    # "de X para Y (e, posteriormente, para Z)": vale o último "para"
    tok = None
    for x in toks:
        antes = sa(t[max(0, x.start() - 40):x.start()])
        if re.search(r'\bpara\W*$', antes):
            tok = x
    if tok is None:
        for x in toks:
            antes = sa(t[max(0, x.start() - 250):x.start()])
            if any(re.search(p, antes) for _, p in ACAO) or 'rating' in antes:
                tok = x
                break
        tok = tok or toks[0]
    pre = sa(t[max(0, tok.start() - 300):tok.start()])
    janela = sa(t[max(0, tok.start() - 300):tok.end() + 200])
    ac = next((a for a, p in ACAO if re.search(p, pre)), '')
    pe = next((a for a, p in PERSP if re.search(r'(?:perspectiva|outlook|observa)\W+(?:\w+\W+){0,6}?' + p, janela)), '')
    pe = pe or next((a for a, p in PERSP if re.search(p, janela)), '')
    obj = 'emissão' if re.search(r'emiss|debentur|serie', pre) and not re.search(r'corporativ|da companhia|do emissor|emissor', pre) else 'emissor'
    return ag, limpa(tok.group(0)), ac, pe, obj


def extrai(t):
    """Uma leitura por agência citada: [(agência, nota_raw, ação, perspectiva, objeto), ...]."""
    t = re.sub(r'\s+', ' ', t.replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"'))
    t = re.sub(r'R ating', 'Rating', t)
    marcas = sorted((m.start(), nome) for nome, rx in AG for m in rx.finditer(t))
    if not marcas:
        return []
    # trecho de cada agência: da sua menção até a menção de outra agência
    trechos, atual, ini = {}, None, 0
    for pos, nome in marcas + [(len(t), None)]:
        if nome != atual:
            if atual:
                trechos.setdefault(atual, []).append(t[ini:pos])
            atual, ini = nome, pos
    out = []
    for nome, partes in trechos.items():
        for parte in partes:
            e = _um(parte, nome)
            if e:
                out.append(e)
                break
    return out


def lista():
    rows = []
    ano = datetime.date.today().year
    for a in range(ANO0, ano + 1):
        url = f'https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/IPE/DADOS/ipe_cia_aberta_{a}.zip'
        z = zipfile.ZipFile(io.BytesIO(get(url, timeout=180)))
        for n in z.namelist():
            for r in csv.DictReader(io.StringIO(z.read(n).decode('latin-1')), delimiter=';'):
                cat = sa(r.get('Categoria'))
                if cat not in ('comunicado ao mercado', 'fato relevante', 'aviso aos debenturistas', 'aviso aos acionistas'):
                    continue
                if not ASSUNTO.search(sa(' '.join([r.get('Assunto') or '', r.get('Tipo') or '', r.get('Especie') or '']))):
                    continue
                rows.append(r)
    best = {}
    for r in rows:
        k = r['Protocolo_Entrega']
        if k not in best or int(r.get('Versao') or 0) > int(best[k].get('Versao') or 0):
            best[k] = r
    return list(best.values())


def main():
    txt = json.loads(gzip.decompress(open(TXT, 'rb').read())) if os.path.exists(TXT) else {}
    fat = json.loads(gzip.decompress(open(FATOS_TXT, 'rb').read())) if os.path.exists(FATOS_TXT) else {}
    rows = lista()
    novos = [r for r in rows if r['Protocolo_Entrega'] not in txt and r['Protocolo_Entrega'] not in fat]
    print('documentos de rating no IPE desde', ANO0, ':', len(rows), '| a baixar:', len(novos))

    def faz(r):
        try:
            return r['Protocolo_Entrega'], re.sub(r'\s+', ' ', pdf_text(get(r['Link_Download']))).strip()[:8000]
        except Exception:
            return r['Protocolo_Entrega'], None

    with ThreadPoolExecutor(4) as ex:
        for k, t in ex.map(faz, novos):
            if t is not None:
                txt[k] = t
    out, sem = [], 0
    for r in rows:
        k = r['Protocolo_Entrega']
        t = txt.get(k) or fat.get(k)
        E = extrai(t) if t else []
        if not E:
            sem += 1
        d = (r.get('Data_Entrega') or r.get('Data_Referencia') or '')[:10]
        for e in E:
            out.append([re.sub(r'\D', '', r.get('CNPJ_Companhia') or '').zfill(14), r.get('Nome_Companhia') or '', d,
                        e[0], nota(e[1]), e[1], e[2], e[3], e[4], r['Link_Download'], k])
    out = [x for x in out if x[4]]
    out.sort(key=lambda x: x[2], reverse=True)
    os.makedirs('dados', exist_ok=True)
    open(TXT, 'wb').write(gzip.compress(json.dumps(txt, ensure_ascii=False).encode(), 9))
    json.dump({'gen': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'), 'fonte': 'CVM IPE (comunicados das companhias)',
               'cols': COLS, 'r': out}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('ratings extraídos:', len(out), '| documentos sem nota em escala nacional:', sem, '| empresas:', len({x[0] for x in out}))


if __name__ == '__main__':
    main()
