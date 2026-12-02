#!/usr/bin/env bash
# Validaciones del propio blueprint. Uso: ./check.sh
#
# Cada control termina en APROBADO, FALLÓ o NO EJECUTADO.
# - Obligatorio: si falla o no se pudo ejecutar, check.sh termina con 1.
# - Opcional: se informa, nunca bloquea.
# Solo «Resultado: APROBADO» significa que todos los obligatorios corrieron y pasaron.
#
# Variables: PYTHON (por defecto python3), SHELLCHECK (por defecto shellcheck),
# ACTIONLINT (por defecto actionlint) y GITLEAKS (ver tools/check-secrets.sh).
# CHECK_STRICT=1 (modo estricto, el que usa el CI): shellcheck y actionlint pasan a ser
# obligatorios. Vacía o 0: opcionales. Otro valor: uso incorrecto (código 2), sin correr nada.
set -uo pipefail

case "${CHECK_STRICT:-}" in
  1) linters=obligatorio ;;
  ""|0) linters=opcional ;;
  *) echo "check.sh: CHECK_STRICT debe ser 1, 0 o vacía" >&2; exit 2 ;;
esac

root="$(cd "$(dirname "$0")" && pwd)"
cd "$root" || exit 1
python="${PYTHON:-python3}"
shellcheck="${SHELLCHECK:-shellcheck}"
actionlint="${ACTIONLINT:-actionlint}"
test_suites=("tools/tests" "tests")

rows=(); details=(); blocking=0; skipped_optional=()
record() {  # estado tipo control [detalle]
  rows+=("$(printf '%-13s %-12s %s' "$1" "$2" "$3")")
  [ -n "${4:-}" ] && details+=("── $3 ──" "$4")
  if [ "$2" = obligatorio ] && [ "$1" != APROBADO ]; then blocking=1; fi
  if [ "$2" = opcional ] && [ "$1" = "NO EJECUTADO" ]; then skipped_optional+=("$3"); fi
}

# Scripts de bash del repo, sin .git
scripts=()
while IFS= read -r -d '' s; do scripts+=("$s"); done < <(find . -path ./.git -prune -o -type f -name '*.sh' -print0 | sort -z)

# 1. Suites de tests (obligatorio)
for suite in "${test_suites[@]}"; do
  name="tests $suite"
  if ! command -v "$python" >/dev/null 2>&1; then
    record "NO EJECUTADO" obligatorio "$name" "No se encontró el intérprete: $python"
  elif [ ! -d "$suite" ]; then
    record "NO EJECUTADO" obligatorio "$name" "No existe la carpeta $suite"
  elif out="$("$python" -m unittest discover -s "$suite" -t "$suite" 2>&1)"; then
    record APROBADO obligatorio "$name ($(grep -oE '^Ran [0-9]+ tests?' <<<"$out" | cut -d' ' -f2) tests)"
  else
    record "FALLÓ" obligatorio "$name" "$(tail -n 30 <<<"$out")"
  fi
done

# 2. Sintaxis de bash (obligatorio)
bad=()
for s in "${scripts[@]}"; do
  bash -n "$s" 2>/dev/null || bad+=("${s#./}")
done
if [ ${#bad[@]} -eq 0 ]; then
  record APROBADO obligatorio "sintaxis bash (${#scripts[@]} scripts)"
else
  record "FALLÓ" obligatorio "sintaxis bash" "$(printf '%s\n' "${bad[@]}")"
fi

# 3. Secretos (obligatorio): Gitleaks sobre el historial; sin Gitleaks es NO EJECUTADO y falla
secrets_tool="tools/check-secrets.sh"
if [ ! -f "$secrets_tool" ]; then
  record "NO EJECUTADO" obligatorio secretos "No existe $secrets_tool"
else
  out="$(bash "$secrets_tool" 2>&1)"
  case $? in
    0) record APROBADO obligatorio secretos ;;
    3) record "NO EJECUTADO" obligatorio secretos "$(tail -n 5 <<<"$out")" ;;
    *) record "FALLÓ" obligatorio secretos "$(tail -n 20 <<<"$out")" ;;
  esac
fi

# 3b. Términos privados: obligatorio si hay lista (fuera del repo); sin lista, NO EJECUTADO opcional,
# porque la lista privada no existe en el CI público.
terms_tool="tools/check-private-terms.py"
if [ ! -f "$terms_tool" ]; then
  record "NO EJECUTADO" opcional "términos privados" "No existe $terms_tool"
elif ! command -v "$python" >/dev/null 2>&1; then
  record "NO EJECUTADO" opcional "términos privados" "No se encontró el intérprete: $python"
else
  out="$("$python" "$terms_tool" 2>&1)"
  case $? in
    0) record APROBADO obligatorio "términos privados" ;;
    3) record "NO EJECUTADO" opcional "términos privados" ;;
    *) record "FALLÓ" obligatorio "términos privados" "$(tail -n 20 <<<"$out")" ;;
  esac
fi

# 4. shellcheck, severidad warning o mayor (opcional; obligatorio con CHECK_STRICT=1)
if ! command -v "$shellcheck" >/dev/null 2>&1; then
  record "NO EJECUTADO" "$linters" shellcheck
elif out="$("$shellcheck" -S warning "${scripts[@]}" 2>&1)"; then
  record APROBADO "$linters" shellcheck
else
  record "FALLÓ" "$linters" shellcheck "$(head -n 40 <<<"$out")"
fi

# 5. actionlint (opcional; obligatorio con CHECK_STRICT=1): workflows del propio repo,
# del módulo quality-gates y de los stacks
workflows=()
for w in .github/workflows/*.yml quality-gates/github/*.yml stacks/*/.github/workflows/*.yml; do [ -f "$w" ] && workflows+=("$w"); done
if ! command -v "$actionlint" >/dev/null 2>&1; then
  record "NO EJECUTADO" "$linters" actionlint
elif [ ${#workflows[@]} -eq 0 ]; then
  record "NO EJECUTADO" "$linters" actionlint "No hay workflows que revisar"
elif out="$("$actionlint" "${workflows[@]}" 2>&1)"; then
  record APROBADO "$linters" "actionlint (${#workflows[@]} workflows)"
else
  record "FALLÓ" "$linters" actionlint "$(head -n 40 <<<"$out")"
fi

printf '%-13s %-12s %s\n' ESTADO TIPO CONTROL
printf '%s\n' "${rows[@]}"
if [ ${#details[@]} -gt 0 ]; then
  echo
  printf '%s\n' "${details[@]}"
fi
echo
if [ "$blocking" -ne 0 ]; then
  echo "Resultado: FALLÓ (un control obligatorio falló o no se ejecutó)"
  exit 1
fi
if [ ${#skipped_optional[@]} -gt 0 ]; then
  echo "Resultado: APROBADO (opcionales no ejecutados: ${skipped_optional[*]})"
else
  echo "Resultado: APROBADO"
fi
