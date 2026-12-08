# Raio-X de Crédito CVM

Painel de crédito das companhias abertas brasileiras: DFP 2021–2026 e ITR 2026 de 861 companhias, a partir dos dados abertos da CVM (DFP, ITR, FRE, cadastro), cotações da B3 (COTAHIST) e descrições públicas.

- `index.html`: o painel inteiro num único arquivo (dados embutidos). É o que o GitHub Pages serve.
- `scripts/`: rotinas que montam a base (padronização das contas, LTM, correção de escala, setores, nomes comerciais, currículos resumidos) e geram o `index.html`.

Métricas: LTM = último exercício + acumulado do ano − mesmo acumulado do ano anterior. EBITDA = EBIT + D&A da DVA. Dívida = empréstimos, financiamentos e debêntures, sem arrendamento. Números não ajustados por itens não recorrentes.
