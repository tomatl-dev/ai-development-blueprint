#!/usr/bin/env bash
# Gate de contrato: el contrato de la API en <head> no rompe a los clientes respecto de <base>.
#
#   check-contract.sh <base> <head> [<contrato>]      (por defecto docs/contract/openapi.json)
#
# Compara las versiones commiteadas en <base> y <head>, no el árbol de trabajo.
# Romper a propósito: «[breaking-contract: <motivo>]» en un commit del rango (sale OMITIDO);
# despliega la API y sus clientes juntos, primero la API.
# Estados y códigos: spec 0002 §3 (APROBADO/NO APLICA/OMITIDO 0, FALLÓ 1, uso 2, NO EJECUTADO 3).
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source-path=SCRIPTDIR source=gate-lib.sh
. "$here/gate-lib.sh"

[ $# -ge 2 ] && [ $# -le 3 ] || gate_usage "Uso: check-contract.sh <base> <head> [<contrato>]"
base="$1"; head="$2"; file="${3:-docs/contract/openapi.json}"

gate_is_commit "$base" || gate_not_run "Sin commit base para comparar (vacío, ceros o inexistente): el gate de contrato no se ejecutó."
gate_is_commit "$head" || gate_not_run "El commit $head no existe: el gate de contrato no se ejecutó."
git cat-file -e "$head:$file" 2>/dev/null || gate_not_run "El commit $head no tiene $file: el gate de contrato no se ejecutó."
git cat-file -e "$base:$file" 2>/dev/null || gate_not_applicable "El commit base no tiene $file (primer contrato); no hay con qué comparar."
command -v python3 >/dev/null 2>&1 || gate_not_run "No está python3: el gate de contrato no se ejecutó."

work="$(mktemp -d)" || gate_not_run "No se pudo crear una carpeta temporal."
trap 'rm -rf -- "$work"' EXIT
git show "$base:$file" >"$work/base.json" && git show "$head:$file" >"$work/head.json" \
  || gate_not_run "No se pudo leer $file de los commits."

python3 "$here/contract_diff.py" "$work/base.json" "$work/head.json"
case $? in
  0) gate_pass ;;
  1) ;;
  *) gate_not_run "No se pudo comparar $file (¿JSON inválido?): el gate de contrato no se ejecutó." ;;
esac

if gate_find_skip breaking-contract "$base" "$head"; then
  echo "::warning::Cambio que rompe el contrato, aceptado en el commit $GATE_SKIP. Despliega la API y sus clientes juntos (primero la API)."
  gate_end OMITIDO 0
fi
gate_old_marker_hint "[rompe contrato]" "$base" "$head" "[breaking-contract: <motivo>]"
gate_fail "El contrato de la API cambió de forma incompatible. Hazlo compatible o, si es a propósito, pon «[breaking-contract: <motivo>]» en un commit."
