#!/usr/bin/env bash
# Reconstrói a visão Debêntures com o que estiver em entrada/ e publica.
# Uso: CREDITDASH_SENHA=... scripts/debentures/atualiza.sh [pasta debentures do projeto]
# Não faz push na main: grava debentures.html na branch publica-debentures; o workflow
# publica-debentures.yml copia o arquivo para a main.
set -euo pipefail
cd "$(dirname "$0")/../.."
P=${1:-/mnt/project-files/debentures}
: "${CREDITDASH_SENHA:?defina CREDITDASH_SENHA}"
git fetch -q origin main
git checkout -q -B publica-debentures origin/main
T=$(mktemp -d)
( cd "$T" && CREDITDASH_DADOS="$OLDPWD/dados" python3 -I "$OLDPWD/scripts/debentures/build_deb.py" "$P/entrada" /mnt/project-files/financeiros-cvm/data.json /mnt/project-files/financeiros-cvm/names.py "$T/deb.json" )
python3 scripts/debentures/page.py scripts/debentures/debentures_tpl.html "$T/deb.json" debentures.html
grep -q 'ENC1:' debentures.html || { echo 'página sem senha: abortado'; exit 1; }
cp "$T/deb.json" "$P/debentures.json"
python3 -c "import json;m=json.load(open('$T/deb.json'))['meta'];print('base',m['base'],'| negócios',m['ndates'][-1] if m['ndates'] else '-','| NTN-B',m['nbdates'][-1] if m['nbdates'] else '-')"
# cadastro público (Detentores, ficha, busca) e grupo econômico acompanham a base
python3 -I scripts/deb_cadastro.py "$P/debentures.json"
python3 scripts/busca.py
python3 -I scripts/grupos.py
git add debentures.html dados/deb_cadastro.json dados/busca.json dados/grupos.json
git -c user.name="CreditDash" -c user.email="creditdash@users.noreply.github.com" commit -q -m "Debêntures: atualização pelos arquivos do e-mail $(TZ=America/Sao_Paulo date +%F)" || { echo 'nada mudou'; exit 0; }
git push -q -f origin publica-debentures
echo PUBLICADO
