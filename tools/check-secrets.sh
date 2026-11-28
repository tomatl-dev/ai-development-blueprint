#!/usr/bin/env bash
# Gate de secretos: Gitleaks (versión fija, --redact) sobre el historial de git del repo actual.
#
#   check-secrets.sh [<base>]     con <base>: solo <base>..HEAD; sin ella (o vacía/ceros): todo el historial
#
# Gitleaks: $GITLEAKS, luego .blueprint/bin/gitleaks del repo y luego PATH (tools/get-gitleaks.sh lo
# obtiene). De cada hallazgo muestra regla, archivo, línea, commit y huella; nunca el secreto ni el
# autor. Un falso positivo va a .gitleaksignore (su huella), con revisión humana; no hay marca de commit.
# Estados y códigos: spec 0002 §3 (APROBADO 0, FALLÓ 1, uso 2, NO EJECUTADO 3).
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source-path=SCRIPTDIR source=gate-lib.sh
. "$here/gate-lib.sh"

[ $# -le 1 ] || gate_usage "Uso: check-secrets.sh [<base>]"
base="${1:-}"
[ "$base" = "0000000000000000000000000000000000000000" ] && base=""

root="$(git rev-parse --show-toplevel 2>/dev/null)" || gate_not_run "No es un repositorio git: el gate de secretos no se ejecutó."
cd "$root" || gate_not_run "No se pudo entrar a la raíz del repositorio."
if [ -n "$base" ]; then
  gate_is_commit "$base" || gate_not_run "El commit base $base no existe: el gate de secretos no se ejecutó."
fi

version="$(grep -m1 '^GITLEAKS_VERSION=' "$here/gitleaks.env" 2>/dev/null | cut -d= -f2)"
[ -n "$version" ] || gate_not_run "Falta la versión fijada de Gitleaks (gitleaks.env)."
gitleaks=""
for candidate in "${GITLEAKS:-}" "$root/.blueprint/bin/gitleaks" "$(command -v gitleaks 2>/dev/null)"; do
  if [ -n "$candidate" ] && [ -x "$candidate" ]; then gitleaks="$candidate"; break; fi
done
[ -n "$gitleaks" ] || gate_not_run "Gitleaks no está disponible; corre $here/get-gitleaks.sh (o define GITLEAKS)."
found="$("$gitleaks" version 2>/dev/null)"; found="${found#v}"
[ "$found" = "$version" ] || gate_not_run "Gitleaks tiene la versión ${found:-desconocida} y se requiere la $version; corre $here/get-gitleaks.sh."
command -v python3 >/dev/null 2>&1 || gate_not_run "No está python3 para leer el reporte de Gitleaks."

work="$(mktemp -d)" || gate_not_run "No se pudo crear una carpeta temporal."
trap 'rm -rf -- "$work"' EXIT
args=(git --redact --no-banner --exit-code 9 --report-format json --report-path "$work/report.json")
[ -n "$base" ] && args+=("--log-opts=$base..HEAD")
# La salida de Gitleaks no se muestra: aunque va con --redact, puede nombrar autores.
"$gitleaks" "${args[@]}" . >"$work/gitleaks.log" 2>&1
code=$?
case "$code" in 0|9) ;; *) gate_not_run "Gitleaks terminó con error ($code): el gate de secretos no se ejecutó." ;; esac
[ -f "$work/report.json" ] || gate_not_run "Gitleaks no generó su reporte: el gate de secretos no se ejecutó."

summary="$(python3 - "$work/report.json" <<'PY'
import json, sys
try:
    findings = json.load(open(sys.argv[1], encoding="utf-8")) or []
except (OSError, ValueError):
    sys.exit(3)
for f in findings:
    # Solo campos sin el secreto ni datos personales (nada de Secret, Match, Author ni Email).
    path, line, rule = f.get("File", "?"), f.get("StartLine", "?"), f.get("RuleID", "?")
    commit = str(f.get("Commit", ""))[:12] or "árbol de trabajo"
    print(f"::error file={path},line={line}::Secreto detectado ({rule}) en {path}:{line}, commit {commit}; huella: {f.get('Fingerprint', '?')}")
PY
)"
parsed=$?
[ "$parsed" -eq 0 ] || gate_not_run "No se pudo leer el reporte de Gitleaks: el gate de secretos no se ejecutó."
if [ -z "$summary" ]; then
  [ "$code" -eq 0 ] || gate_not_run "Gitleaks informó hallazgos, pero el reporte está vacío."
  if [ -n "$base" ]; then echo "Sin secretos en $base..HEAD."; else echo "Sin secretos en todo el historial."; fi
  gate_pass
fi
echo "$summary"
echo "Si un hallazgo es un falso positivo, una persona agrega su huella a .gitleaksignore (no lo hace un agente sin aprobación)."
gate_fail "Gitleaks encontró $(wc -l <<<"$summary") posible(s) secreto(s); los valores no se muestran (--redact)."
