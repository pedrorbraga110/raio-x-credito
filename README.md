# CreditDash

Painel de crédito privado (antes chamado Raio-X de Crédito CVM) das companhias abertas brasileiras: DFP 2021–2026 e ITR 2026 de 861 companhias, a partir dos dados abertos da CVM (DFP, ITR, FRE, cadastro), cotações da B3 (COTAHIST) e descrições públicas.

- `index.html`: Início, "o que mudou hoje" (KPIs, spreads que mais andaram, negócios do dia, manchetes do Morning, ofertas novas, eventos da semana, fluxo dos fundos e favoritos com alertas). Gerado por `scripts/home.py` a partir de `scripts/home_body.html`.
- `companhias.html`: financeiros das companhias abertas num único arquivo (dados embutidos), com a ficha única do emissor na aba "Visão geral" (`companhias.html#c-<código CVM>`; emissor sem DFP em `#e-<CNPJ>`). Links antigos `index.html#c-...` são redirecionados.
- `scripts/`: rotinas que montam a base (padronização das contas, LTM, correção de escala, setores, nomes comerciais, currículos resumidos) e geram o `index.html`.

Métricas: LTM = último exercício + acumulado do ano − mesmo acumulado do ano anterior. EBITDA = EBIT + D&A da DVA. Dívida = empréstimos, financiamentos e debêntures, sem arrendamento. Números não ajustados por itens não recorrentes.

## Fundos de crédito (`fundos.html`)

Captação líquida e patrimônio dos fundos de debêntures incentivadas (Lei 12.431), crédito livre e high grade, com ranking de gestores e de fundos. `coleta/fundos.py` roda no GitHub Actions (`.github/workflows/fundos.yml`, de segunda a sábado às 07h00) e grava `dados/fundos.json` a partir do informe diário e do cadastro de fundos da CVM. A página lê esse arquivo ao abrir.

## Detentores de debêntures (`detentores.html`)

Quem carrega cada debênture, por emissor, papel ou gestor, com a variação em 1, 3, 6 e 12 meses separada em compras menos vendas e o resto (preço, juros, amortização), e a evolução mês a mês na ficha. `coleta/holders.py` roda no GitHub Actions (`.github/workflows/holders.yml`, às segundas às 07h30) e grava `dados/holders.json` a partir da carteira mensal dos fundos (CDA) da CVM. O histórico de 13 meses fica em `dados/holders_hist.json.gz` e só é refeito quando o mês de referência muda. A referência é o mês mais recente sem posições em sigilo (a CVM permite até 90 dias). Emissor, remuneração e estoque vêm de `dados/deb_cadastro.json`, gerado da base de debêntures (SND e ANBIMA).

## Curva de juros (`curva.html`)

Juro pré (LTN, NTN-F), juro real (NTN-B, NTN-B Principal) e inflação implícita por duration, com comparação entre datas, histórico por prazo fixo e tabela de títulos. `coleta/curva.py` roda no GitHub Actions (`.github/workflows/curva.yml`, dias úteis às 08h15 e 18h30) e grava `dados/curva.json` com as taxas do Tesouro Direto publicadas no Tesouro Transparente (dados abertos), desde 2020.

## Morning (`morning.html`)

As notícias de crédito privado do dia selecionadas pelo clipping diário (repositório privado `clipping-credito`, que manda o clipping no Telegram): destaque, macro, setores, empresas e documentos da CVM, com links para as matérias, filtro de watchlist e busca nos últimos 120 dias. A tarefa agendada das 06h04 dispara o clipping e, quando ele termina, filtra o arquivo do dia com `coleta/morning.jq` (só curadoria, títulos e links, sem o texto das matérias), compacta (gzip + base64) e dispara `.github/workflows/morning.yml`, que roda `coleta/morning.py` e grava `dados/morning.json`.

## Ofertas (`ofertas.html`)

O Radar de Ofertas (repositório `radar-de-ofertas`, link próprio do time em https://pedrorbraga110.github.io/radar-de-ofertas/) aparece dentro do CreditDash num quadro abaixo da barra e das abas. Não há cópia nem workflow aqui: o quadro carrega a versão publicada do Radar, que se atualiza sozinha várias vezes ao dia. Como as duas páginas ficam no mesmo endereço `pedrorbraga110.github.io`, a página aplica o tema claro/escuro do CreditDash no Radar, esconde o título repetido e guarda a visão e os filtros no endereço (`ofertas.html#volume`). Mudanças de layout do Radar continuam em `template.html` do `radar-de-ofertas`.

## Mercado (`mercado.html`)

Monitor de cotações no estilo da planilha de mercado da mesa. Os quadros (bolsa, juros futuros DI1, dólar e real, moedas, bolsas lá fora e commodities) e a fita do topo são widgets gratuitos do TradingView, carregados no navegador de quem abre a página: a B3 aparece com cerca de 15 minutos de atraso e nada é gravado no repositório. Selic meta, CDI, IPCA 12 meses e PTAX vêm da API pública do Banco Central (SGS e PTAX), também lidas no navegador. As tabelas de títulos públicos e de juros nos EUA reaproveitam `dados/curva.json` e `dados/curva_eua.json` (ver Curva de juros). Para trocar ou incluir ativos, edite as listas `GR` (quadros) e `TAPE` (fita) no script da página; nem todo símbolo é liberado nos widgets gratuitos (taxas de títulos de governo em tempo real e minério de ferro não são).

## Padrão comum (`cd.js` e `cd.css`)

Toda aba carrega `cd.js` e `cd.css`: menu em seções (Hoje, Mercado, Primário, Secundário, Emissor e alocação; gerado por `scripts/nav.py`), busca global com Ctrl+K ou ⌘K (índice em `dados/busca.json`, gerado por `scripts/busca.py`; rodar de novo quando entrarem companhias, debêntures ou fundos novos), favoritos guardados no aparelho, data dos dados no canto do título, botão Excel (.xlsx) acima de toda tabela e números alinhados à direita. `#q=texto` no endereço preenche a busca da aba (ex.: `detentores.html#q=Vibra`).

Densidade: o botão "Compacto" (padrão) aperta cabeçalho, menu e tabelas para caber mais linhas na tela; "Confortável" volta ao espaçamento antigo (guardado em `creditdash-dens`). Atalhos (tecla `?` mostra a lista): `/` busca da aba, ↑ ↓ ou j k andam pelas linhas, Enter abre, Shift + clique marca linhas e Ctrl+C copia as marcadas com cabeçalho (cola no Excel), Esc limpa. Botão "Copiar" ao lado do Excel em toda tabela. Valores em R$: mi até R$ 10 bi, bi acima; sinal negativo tipográfico (−).

Debêntures: filtros (busca, indexador, setor, rating, Lei 12.431, faixa de duration) e o papel-alvo valem para Base, Negócios e Spread × duration ao mesmo tempo (teclas 1, 2, 3; filtros guardados em `creditdash-deb-f`, alvo no endereço). Na Base, a ficha abre ao lado da tabela em telas largas e a coluna Var. compara com D-1, 5 pregões ou o início da base. Negócios abre em "Fora da curva": cada negócio contra a indicativa ANBIMA do mesmo dia (não a da data-base), em p.p. e em σ (desvio ÷ meia largura do intervalo indicativo). Spread × duration: pares por subsetor e rating (padrão), setor e rating, setor, rating ou mercado; zoom arrastando um retângulo; ajuste sem os papéis em stress (mais de 3 p.p. acima da curva); "Precificar emissão nova" (tecla P) dá o spread justo, a faixa de ± 1 desvio, a taxa equivalente e os 5 pares mais próximos. Barato em azul e caro em laranja. A estrela "watchlist" na ficha guarda o papel em `creditdash-papeis`, mostrado no Início.

Fontes e reserva do Banco Central: o Início mostra a data de cada base (Banco Central, curva, taxas ANBIMA, negócios B3, Morning, fatos relevantes, fundos, ofertas) e marca como atrasada a que passou do atraso normal da fonte, em dias úteis. Selic, CDI, IPCA e PTAX vêm da API do Banco Central no navegador; se ela não responder, o Início e o Mercado usam `dados/bcb.json`, gravado por `coleta/bcb.py` no workflow `curva.yml`.

Cadastro público e grupo econômico: `scripts/deb_cadastro.py` gera `dados/deb_cadastro.json` da base da aba Debêntures, com o estoque a mercado (quantidade em mercado × PU mediano de marcação dos fundos) usado no % do estoque de Detentores. `scripts/grupos.py` gera `dados/grupos.json` com as controladas (50% ou mais, pelo Formulário de Referência) de cada companhia, mostradas no bloco "Grupo econômico" da ficha. Os dois rodam em `scripts/debentures/atualiza.sh` a cada atualização da base.

Spread, rating e negócios das debêntures continuam só na área com senha: o Início e a ficha leem a base da aba Debêntures com a chave que ela guarda no aparelho depois da senha ("Lembrar neste aparelho"); sem a chave, esses blocos mostram um campo de senha que libera ali mesmo (mesma derivação da aba; só a chave derivada fica no aparelho). O Início também tem "Desde sua última visita" (`creditdash-visita`), papéis acompanhados, negócios fora da curva do último pregão, spreads que mais andaram (IPCA+ ou DI+, D-1, 5 pregões ou janela) e índices de spread por faixa de rating.
