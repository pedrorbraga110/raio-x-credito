"""Gera index.html (Início) a partir de scripts/home_body.html, com cabeçalho, tema e formato iguais aos de fundos.html.
Uso (na raiz do repo): python3 scripts/home.py"""
import re, subprocess, sys
f = open('fundos.html', encoding='utf-8').read()
head = f[:f.index('<link rel="stylesheet" href="cd.css">')]
head = re.sub(r'<title>[^<]*</title>', '<title>CreditDash · Início</title>', head)
head = re.sub(r'<meta name="claude:search" content="[^"]*">', '<meta name="claude:search" content="Início do CreditDash: o que mudou hoje no crédito privado brasileiro. Selic, CDI, IPCA, dólar, NTN-B e pré, spread mediano das debêntures, maiores movimentos de spread, negócios fora da curva, índices de spread por rating, manchetes do Morning, ofertas novas, vencimentos e fatos relevantes, fluxo dos fundos de crédito e favoritos e papéis acompanhados com alertas, o que mudou desde a última visita.">', head)
header = re.search(r'<header class="brand">.*?</header>', f, re.S).group(0)
tail = f[f.rindex("<script>(function(){var b=document.getElementById('tema')"):]
body = open('scripts/home_body.html', encoding='utf-8').read()
body = body.replace('<!--HEADER-->', header).replace('<!--NAV-->', '<nav class="tabs" aria-label="Visões"></nav>')
s = head + '\n<link rel="stylesheet" href="cd.css"><script src="cd.js"></script>\n' + body + tail
open('index.html', 'w', encoding='utf-8').write(s)
subprocess.run([sys.executable, 'scripts/nav.py', 'index.html'], check=True)
