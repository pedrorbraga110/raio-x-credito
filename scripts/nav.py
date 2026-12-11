"""Menu do CreditDash em seções (Mercado, Primário, Secundário, Emissor e alocação), igual em todas as abas.

Uso: python3 scripts/nav.py arquivo.html [arquivo2.html ...]
Reescreve o <nav ... aria-label="Visões"> de cada página e põe cd.css/cd.js no <head>.
A aba atual sai do nome do arquivo (debentures_tpl.html conta como debentures.html).
Página nova: incluir aqui em PAGINA e no menu abaixo, na ordem do Pedro dentro de cada seção.
"""
import re, sys, os

MENU = [
    ('Hoje', [('inicio', 'index.html', 'Início')]),
    ('Mercado', [('morning', 'morning.html', 'Morning'), ('curva', 'curva.html', 'Curva'), ('mercado', 'mercado.html', 'Mercado')]),
    ('Primário', [('ofertas', 'ofertas.html', 'Ofertas')]),
    ('Secundário', [('debentures', 'debentures.html', 'Debêntures'), ('matriz', 'debentures.html#matriz', 'Spread × duration'),
                    ('bancarios', 'bancarios.html', 'Ativos bancários')]),
    ('Emissor e alocação', [('companhias', 'companhias.html', 'Companhias'), ('comparar', 'companhias.html#cmp', 'Comparar'),
                            ('fundos', 'fundos.html', 'Fundos'), ('detentores', 'detentores.html', 'Detentores')]),
]
PAGINA = {'index.html': 'inicio', 'morning.html': 'morning', 'curva.html': 'curva', 'mercado.html': 'mercado', 'ofertas.html': 'ofertas',
          'debentures.html': 'debentures', 'debentures_tpl.html': 'debentures', 'bancarios.html': 'bancarios',
          'companhias.html': 'companhias', 'index_src.html': 'companhias', 'fundos.html': 'fundos', 'detentores.html': 'detentores'}


def nav(atual, extra=''):
    out = []
    for g, itens in MENU:
        ks = []
        for k, href, txt in itens:
            if atual == 'companhias' and k in ('companhias', 'comparar'):
                # na aba Companhias os dois botões trocam a visão sem recarregar (o script da página cuida da marcação)
                ks.append(f'<button data-v="{"list" if k == "companhias" else "cmp"}" role="tab">{txt}</button>')
                continue
            on = k == atual
            ks.append(f'<a href="{href}" data-k="{k}"' + (' class="on" aria-current="page"' if on else '') + f'>{txt}</a>')
        out.append(f'<div class="grp"><span class="gl">{g}</span><div class="gk">{"".join(ks)}</div></div>')
    ids = ' id="topnav" role="tablist"' if atual == 'companhias' else ''
    cls = 'tabs topnav gnav' if atual == 'companhias' else 'tabs gnav'
    return f'<nav class="{cls}"{ids} aria-label="Visões">{"".join(out)}{extra}</nav>'


HEAD = '<link rel="stylesheet" href="cd.css"><script src="cd.js"></script>'

for f in sys.argv[1:]:
    s = open(f, encoding='utf-8').read()
    atual = PAGINA[os.path.basename(f)]
    m = re.search(r'<nav class="tabs[^"]*"[^>]*aria-label="Visões"[^>]*>.*?</nav>', s, re.S)
    assert m, f
    ext = re.search(r'<a class="ext"[^>]*>.*?</a>', m.group(0))
    s = s[:m.start()] + nav(atual, ext.group(0) if ext else '') + s[m.end():]
    s = s.replace('index.html#c-', 'companhias.html#c-')
    if 'href="cd.css"' not in s:
        i = s.index('</head>')
        s = s[:i] + HEAD + s[i:]
    open(f, 'w', encoding='utf-8').write(s)
    print(f, atual)
