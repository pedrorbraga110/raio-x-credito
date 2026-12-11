"""Morning: junta o clipping diário de crédito privado em dados/morning.json.

Entrada: o pacote compacto do clipping (já filtrado por coleta/morning.jq: só a
curadoria e as notícias/documentos que ela cita, sem o texto das matérias).
  python coleta/morning.py AAAA-MM-DD arquivo.json      # arquivo
  MORNING_PACOTE=<gzip+base64> python coleta/morning.py AAAA-MM-DD   # input do workflow
"""
import base64, gzip, json, os, re, sys
from pathlib import Path

ARQ = Path(__file__).resolve().parent.parent / 'dados' / 'morning.json'
MANTER = 120  # dias de clipping guardados


def hm(s):
    # '2026-12-10 19:17:40-03:00' -> '2026-12-10 19:17'
    return (s or '')[:16]


def link(u):
    # redirect da Folha: tira o prefixo redir.folha...*
    if 'redir.folha' in u and '*' in u:
        return u.split('*', 1)[1]
    # Google News: a página de artigo (abre e redireciona), não a do feed RSS
    return u.replace('news.google.com/rss/articles/', 'news.google.com/articles/')


def fontes(ids, N):
    ns = [N[i] for i in ids or [] if i in N and N[i].get('link')]
    ns.sort(key=lambda n: 'news.google.com' in n['link'])  # prefere o link direto do jornal
    out, vistos = [], set()
    for n in ns:
        f = n.get('fonte') or ''
        if f in vistos:
            continue
        vistos.add(f)
        out.append({'f': f, 'l': link(n['link']), 't': n.get('titulo') or '', 'p': hm(n.get('publicado'))})
    out.sort(key=lambda x: x['p'] or '9')
    return out


def wl(ids, N):
    for i in ids or []:
        w = (N.get(i) or {}).get('watchlist')
        if w:
            return w if isinstance(w, str) else True
    return None


TAG = re.compile(r'^\s*\[([^\]]{2,30})\]\s*')


def dia(data, P):
    C = P.get('curadoria') or {}
    N = {n['id']: n for n in P.get('noticias') or [] if n.get('id')}
    F = {c['id']: c for c in P.get('cvm') or [] if c.get('id')}
    e = {'d': data, 'destaque': (C.get('destaque') or '').strip(),
         'n': [P.get('n_noticias'), P.get('n_cvm')],
         'macro': [], 'setorial': [], 'empresas': [], 'cvm': []}
    for it in C.get('macro') or []:
        e['macro'].append({'r': it.get('resumo', ''), 'f': fontes(it.get('ids'), N), 'w': wl(it.get('ids'), N)})
    for it in C.get('setorial') or []:
        e['setorial'].append({'s': it.get('setor', ''), 'r': it.get('resumo', ''), 'f': fontes(it.get('ids'), N), 'w': wl(it.get('ids'), N)})
    for it in C.get('empresas') or []:
        r, nome = it.get('resumo', ''), it.get('empresa', '')
        if nome:  # evita "Motiva: Motiva: lucro..."
            r = re.sub(rf'^{re.escape(nome)}\s*[:\-–]?\s*', '', r, flags=re.I)
            r = r[:1].upper() + r[1:]
        e['empresas'].append({'e': nome, 'r': r, 'f': fontes(it.get('ids'), N), 'w': wl(it.get('ids'), N)})
    for it in C.get('fatos_relevantes') or []:
        c = F.get(it.get('id')) or {}
        r = it.get('resumo', '')
        m = TAG.match(r)
        tipo = m.group(1) if m else ''
        if m:
            r = r[m.end():]
        if not tipo:
            cat = c.get('categoria') or 'Fato Relevante'
            tipo = {'Fato Relevante': 'Fato relevante', 'Comunicado ao Mercado': 'Comunicado',
                    'Reunião da Administração': 'Ata'}.get(cat, cat)
        e['cvm'].append({'e': it.get('empresa') or c.get('empresa', ''), 'r': r, 'tipo': tipo,
                         'rs': c.get('empresa', ''), 'a': c.get('assunto', ''), 'p': hm(c.get('entregue')),
                         'l': c.get('link', ''), 'w': c.get('watchlist') or None})
    # remove chaves vazias para economizar
    for k in ('macro', 'setorial', 'empresas', 'cvm'):
        for x in e[k]:
            for kk in [kk for kk, v in x.items() if v in (None, '', [])]:
                del x[kk]
    return e


def main():
    data = sys.argv[1]
    assert re.fullmatch(r'\d{4}-\d{2}-\d{2}', data), 'data inválida'
    if len(sys.argv) > 2:
        P = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
    else:
        P = json.loads(gzip.decompress(base64.b64decode(os.environ['MORNING_PACOTE'])))
    assert isinstance(P.get('curadoria'), dict), 'pacote sem curadoria'
    D = json.loads(ARQ.read_text(encoding='utf-8')) if ARQ.exists() else {'dias': []}
    dias = {x['d']: x for x in D['dias']}
    dias[data] = dia(data, P)
    D['dias'] = [dias[k] for k in sorted(dias, reverse=True)][:MANTER]
    ARQ.parent.mkdir(exist_ok=True)
    ARQ.write_text(json.dumps(D, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    x = D['dias'][0]
    print(f"{data}: {len(dias[data]['macro'])} macro, {len(dias[data]['setorial'])} setorial, "
          f"{len(dias[data]['empresas'])} empresas, {len(dias[data]['cvm'])} CVM; {len(D['dias'])} dias no arquivo; mais recente {x['d']}")


if __name__ == '__main__':
    main()
