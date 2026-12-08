# shellcheck shell=bash
# Funciones comunes de los gates (spec 0002 §3). Se carga con `source`; no se ejecuta sola.
#
# Estados y códigos: APROBADO, NO APLICA y OMITIDO (0), FALLÓ (1), uso incorrecto (2)
# y NO EJECUTADO (3). La última línea de cada gate es «Resultado: <ESTADO>».

gate_end() {  # $1 = estado, $2 = código
  echo "Resultado: $1"
  exit "$2"
}
gate_pass() { gate_end APROBADO 0; }
gate_not_applicable() { echo "::notice::$1"; gate_end "NO APLICA" 0; }
gate_fail() { echo "::error::$1"; gate_end "FALLÓ" 1; }
gate_usage() { echo "::error::$1"; gate_end "USO INCORRECTO" 2; }
gate_not_run() { echo "::error::$1"; gate_end "NO EJECUTADO" 3; }

# Comprueba que $1 sea un commit; vacío o ceros (primer push de una rama) no lo son.
gate_is_commit() {
  [ -n "$1" ] && [ "$1" != "0000000000000000000000000000000000000000" ] && git cat-file -e "$1^{commit}" 2>/dev/null
}

# Deja en GATE_FROM el commit desde el que se compara $1 (base) con $2 (head): su merge-base, el punto donde
# nace la rama (spec 0002 §3). Comparar contra la punta de la base mete al revés lo que entró a la base después
# (en un PR de GitHub, `pull_request.base.sha` es esa punta). Si la base es ancestro de head, es la base misma.
# Sin ancestro común (historias no relacionadas o un clon superficial): NO EJECUTADO.
gate_from_merge_base() {
  GATE_FROM="$(git merge-base "$1" "$2" 2>/dev/null)" \
    || gate_not_run "$1 y $2 no tienen un ancestro común (¿historias no relacionadas o un clon superficial?): el gate no se ejecutó."
  if [ "$GATE_FROM" != "$(git rev-parse "$1^{commit}")" ]; then
    echo "Se compara desde el punto donde nace la rama (${GATE_FROM:0:7}), no desde la punta de la base (${1:0:7})."
  fi
}

# Busca la marca de omisión «[$1: <motivo>]» en los commits de $2..$3.
# Si hay una con motivo, deja en GATE_SKIP «<commit abreviado>: <motivo>» y devuelve 0.
# Avisa (::warning::) de cada marca sin motivo; esas no omiten nada.
gate_find_skip() {
  local name="$1" range="$2..$3" sha marker reason
  GATE_SKIP=""
  while IFS= read -r sha; do
    while IFS= read -r marker; do
      [ -n "$marker" ] || continue
      reason="${marker#"[$name"}"; reason="${reason%]}"
      reason="${reason#:}"
      reason="$(printf '%s' "$reason" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')"
      if [ -n "$reason" ]; then
        [ -n "$GATE_SKIP" ] || GATE_SKIP="${sha:0:7}: $reason"
      else
        echo "::warning::El commit ${sha:0:7} tiene la marca «[$name]» sin motivo: no omite el gate. Usa «[$name: <motivo>]»."
      fi
    done < <(git log -1 --format=%B "$sha" | grep -oE "\[$name(:[^]]*)?\]")
  done < <(git rev-list "$range")
  [ -n "$GATE_SKIP" ]
}

# Avisa si algún commit de $2..$3 usa la marca anterior $1, que ya no omite; sugiere $4.
gate_old_marker_hint() {
  if git log --format=%B "$2..$3" | grep -qiF -- "$1"; then
    echo "La marca «$1» ya no omite el gate; usa «$4»."
  fi
}
