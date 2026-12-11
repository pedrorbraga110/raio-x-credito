"""Aplica a Visão geral (ficha única do emissor) no script da aba Companhias.
Uso: python3 scripts/ficha_patch.py companhias.html   (também serve para o index_src.html do pipeline da CVM)
Idempotente: não faz nada se a página já tiver a Visão geral."""
import sys, os
f = sys.argv[1]
s = open(f, encoding='utf-8').read()
G = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ficha_geral.js'), encoding='utf-8').read()
if 'function geralShell(' in s:  # já aplicado: só troca o bloco da Visão geral pela versão atual
    i = s.index('/* ===== Visão geral'); j = s.index('\nasync function renderCo(', i)
    open(f, 'w', encoding='utf-8').write(s[:i] + G + s[j:]); print('atualizado', f); sys.exit()
R = [
    ("let cur=null,tab='emp';", "let cur=null,tab='ger';"),
    ("async function renderCo(c){", G + "\nasync function renderCo(c){"),
    ('<div class="tabs" role="tablist"><button data-t="emp"',
     '<div class="tabs" role="tablist"><button data-t="ger" class="${tab===\'ger\'?\'on\':\'\'}" role="tab" aria-selected="${tab===\'ger\'}">Visão geral</button><button data-t="emp"'),
    ('<button id="tocmp" data-cd="${esc(c.cd)}">Comparar com pares</button>',
     '<button id="tocmp" data-cd="${esc(c.cd)}">Comparar com pares</button>${CD.fav.button({n:c.n,cd:c.cd,cnpj:c.cnpj})}'),
    ("  if(tab==='fin'){$('#vco').innerHTML=shell(financeiro(c,ps));drawChart(c);}",
     "  if(tab==='ger'){$('#vco').innerHTML=shell(geralShell(c));geralFill(c,{n:c.n,rs:c.rs,cd:c.cd,cnpj:c.cnpj},()=>cur===c&&tab==='ger');}\n  else if(tab==='fin'){$('#vco').innerHTML=shell(financeiro(c,ps));drawChart(c);}"),
    ("const c=h.startsWith('c-')&&byId[h.slice(2)];const cm=h.startsWith('cmp');",
     "const c=h.startsWith('c-')&&byId[h.slice(2)];const cm=h.startsWith('cmp');const em=!c&&/^e-\\d{14}$/.test(h)?h.slice(2):null;"),
    ("$('#vlist').hidden=!!(c||cm);$('#top').hidden=!!c;$('#topnav').hidden=!!c;$('#vco').hidden=!c;$('#vcmp').hidden=!cm;",
     "$('#vlist').hidden=!!(c||cm||em);$('#top').hidden=!!(c||em);$('#vco').hidden=!(c||em);$('#vcmp').hidden=!cm;"),
    ("  if(c){renderCo(c);window.scrollTo(0,0);}else if(cm)",
     "  if(em){renderEm(em);window.scrollTo(0,0);}else if(c){renderCo(c);window.scrollTo(0,0);}else if(cm)"),
    ("try{const t=localStorage.getItem('rx-tab');if(t==='emp'||t==='fin'||t==='fat')tab=t;}catch(e){}",
     "try{const t=localStorage.getItem('rx-tab');if(t==='ger'||t==='emp'||t==='fin'||t==='fat')tab=t;}catch(e){}"),
    ("  if(e.target.id==='tocmp'){",
     "  const gg=e.target.closest('[data-go]');if(gg){tab=gg.dataset.go;try{localStorage.setItem('rx-tab',tab);}catch(x){}renderCo(cur).then(()=>$('#sbar')?.scrollIntoView());return;}\n  if(e.target.id==='tocmp'){"),
    ("]).then(([d,e])=>{EQ=e;load(d);})",
     "]).then(([d,e])=>{EQ=e;load(d);if(window.CD&&d.gen)CD.asof('Base CVM de '+CD.dmy(d.gen.slice(0,10)));})"),
]
for a, b in R:
    n = s.count(a)
    assert n == 1, (f, n, a[:80])
    s = s.replace(a, b)
open(f, 'w', encoding='utf-8').write(s)
print('ok', f)
