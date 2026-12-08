#!/usr/bin/env bash
# Gate de CHANGELOG: el código cambiado en <base>..<head> trae líneas nuevas en CHANGELOG.md.
# Compara desde el merge-base de <base> y <head> (donde nace la rama), no desde la punta de <base>.
#
#   check-changelog.sh <base> <head> [<regex de rutas de código>]
#
# Sin regex (o vacía), cuenta como código todo cambio salvo CHANGELOG.md, docs/ y *.md.
# Omitir a propósito: «[skip-changelog: <motivo>]» en un commit del rango (sale OMITIDO).
# Estados y códigos: spec 0002 §3 (APROBADO/NO APLICA/OMITIDO 0, FALLÓ 1, uso 2, NO EJECUTADO 3).
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source-path=SCRIPTDIR source=gate-lib.sh
. "$here/gate-lib.sh"

[ $# -ge 2 ] && [ $# -le 3 ] || gate_usage "Uso: check-changelog.sh <base> <head> [<regex de rutas de código>]"
base="$1"; head="$2"; code_paths="${3:-}"

gate_is_commit "$base" || gate_not_run "Sin commit base para comparar (vacío, ceros o inexistente): el gate de CHANGELOG no se ejecutó."
gate_is_commit "$head" || gate_not_run "El commit $head no existe: el gate de CHANGELOG no se ejecutó."
gate_from_merge_base "$base" "$head"

changed="$(git diff --name-only "$GATE_FROM" "$head")" || gate_not_run "git diff falló: el gate de CHANGELOG no se ejecutó."
if [ -n "$code_paths" ]; then
  code="$(grep -E -- "$code_paths" <<<"$changed")"
  [ $? -le 1 ] || gate_usage "La expresión de rutas de código no es válida para grep -E."
else
  code="$(grep -vE '^CHANGELOG\.md$|^docs/|\.md$' <<<"$changed")"
fi
[ -n "$code" ] || gate_not_applicable "No cambió código; no hace falta CHANGELOG."

added="$(git diff --numstat "$GATE_FROM" "$head" -- CHANGELOG.md | cut -f1)"
if [ -n "$added" ] && [ "$added" != "-" ] && [ "$added" -gt 0 ]; then
  echo "CHANGELOG.md agrega $added línea(s)."
  gate_pass
fi

if gate_find_skip skip-changelog "$base" "$head"; then
  echo "::warning::Gate de CHANGELOG omitido en el commit $GATE_SKIP"
  gate_end OMITIDO 0
fi
gate_old_marker_hint "[sin changelog]" "$base" "$head" "[skip-changelog: <motivo>]"
echo "Código cambiado sin entrada en CHANGELOG.md:"
echo "  ${code//$'\n'/$'\n'  }"
gate_fail "Cambió código pero CHANGELOG.md no agrega ninguna línea. Agrega una entrada en la sección de cambios sin publicar o, si no aplica, pon «[skip-changelog: <motivo>]» en un commit."
