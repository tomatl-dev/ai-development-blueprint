#!/usr/bin/env bash
# Instala el AI Development Blueprint en un proyecto nuevo o existente sin sobrescribir nada.
#
#   ./install.sh [opciones] <destino> <nombre> <descripción>      (ayuda: ./install.sh --help)
#   ./install.sh --diff [opciones] <destino>                       (actualizar: spec 0005)
#
# Diseño y criterios: docs/specs/0001-installer.md. Fases:
#   1. argumentos (código 2)  2. blueprint y VERSION (código 1)  3. destino (código 3)
#   4. plan en una carpeta temporal  5. escritura (salvo --dry-run)  6. resumen
# Requiere bash >= 4 y GNU coreutils (ln -T, stat -c, chmod --reference). git es opcional.
set -uo pipefail

# --- 0. Entorno: antes de cualquier sintaxis de bash 4 (macOS trae bash 3.2 y utilidades BSD) ---
if [ -z "${BASH_VERSINFO:-}" ] || [ "${BASH_VERSINFO[0]}" -lt 4 ]; then
  echo "install.sh: necesita bash 4 o más; este es ${BASH_VERSION:-desconocido}." >&2
  echo "  En macOS: brew install bash coreutils" >&2
  echo "  y corre: \"\$(brew --prefix)/bin/bash\" install.sh <opciones> <destino> <nombre> <descripción>" >&2
  exit 1
fi
if ! stat -c %s -- "$0" >/dev/null 2>&1; then
  echo "install.sh: necesita GNU coreutils (stat -c, ln -T, chmod --reference)." >&2
  echo "  En macOS: brew install coreutils" >&2
  echo "  y antes de correrlo: export PATH=\"\$(brew --prefix coreutils)/libexec/gnubin:\$PATH\"" >&2
  exit 1
fi

usage() {
  cat <<'HELP'
Uso: ./install.sh [opciones] <destino> <nombre> <descripción>

Instala el AI Development Blueprint en <destino> (nuevo o existente) sin
sobrescribir ningún archivo. Correrlo otra vez, cualquier día, da el mismo resultado.

  -h, --help              Muestra esta ayuda y termina con 0. No valida nada más.
  -n, --dry-run           Simula: mismo resumen, sin escribir en el destino.
      --diff              Para actualizar un proyecto ya instalado: compara el destino con
                          esta versión y clasifica cada archivo (al día, nuevo, con otro
                          nombre, actualizable o del proyecto). Solo lee. Toma las opciones
                          de .blueprint/version; <nombre> y <descripción> son opcionales.
      --no-api            El proyecto no ofrece API propia. Alias: --sin-api.
      --adapters LISTA    Separados por comas: claude, copilot, cursor, codex.
                          Por defecto: claude,copilot. cursor y codex leen AGENTS.md
                          de forma nativa: se aceptan y no copian nada.
      --stack NOMBRE      Uno de stacks/ (python-fastapi, node-vite).
      --update-gitignore  Agrega al .gitignore existente las líneas que falten.
      --                  Fin de las opciones (para un destino que empieza con «-»).

Las opciones pueden ir antes o después de los argumentos. --adapters y --stack
aceptan también la forma --opción=valor. Cada opción se da una sola vez.

Códigos de salida:
  0  terminó (puede haber pendientes de revisión)
  1  fallo durante la escritura, o error interno (VERSION inválido, blueprint incompleto)
  2  uso incorrecto (opción, argumento, adaptador o stack inválido)
  3  destino inválido (archivo, dentro del blueprint o sin permisos)

Con --diff: 0 todo al día; 1 hay archivos nuevos o actualizables; 2 uso incorrecto;
3 destino inválido o sin .blueprint/version (instala primero).
HELP
}

ALL_ADAPTERS=(claude copilot cursor codex)
NATIVE_ADAPTERS=(cursor codex)   # leen AGENTS.md sin archivos extra (ARCHITECTURE §3)
DEFAULT_ADAPTERS="claude,copilot"
TOOLS_ALWAYS=(check-changelog.sh gate-lib.sh check-secrets.sh get-gitleaks.sh gitleaks.env)
WORKFLOW_SRC="quality-gates/github/quality-gates.yml"   # spec 0002 §4
WORKFLOW_REL=".github/workflows/quality-gates.yml"
TOOLS_API=(check-contract.sh contract_diff.py)
ADR_REL="docs/adr/0001-adopt-this-methodology.md"   # única fuente de fecha recuperable (spec §7.5)
VERSION_REL=".blueprint/version"
ALIASES_REL="install-aliases.tsv"                 # nombres anteriores (spec 0005)
OWNED_PREFIXES=(.blueprint/tools/ .blueprint/stack/ .claude/hooks/ .claude/skills/)   # del blueprint
OWNED_FILES=(".github/workflows/quality-gates.yml" ".claude/settings.json")
TEMPLATE_EXTENSIONS="md mdc yml yaml toml sh py js mjs json txt"
SEMVER_RE='^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-((0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)(\.(0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*))*))?(\+([0-9A-Za-z-]+(\.[0-9A-Za-z-]+)*))?$'

die_usage() { printf 'install.sh: %s\n' "$1" >&2; printf 'Usa ./install.sh --help para ver la ayuda.\n' >&2; exit 2; }
die_internal() { printf 'install.sh: %s\n' "$1" >&2; exit 1; }
die_dest() { printf 'install.sh: destino inválido: %s\n' "$1" >&2; exit 3; }

# --- 1. Argumentos ----------------------------------------------------------

for arg in "$@"; do
  [ "$arg" = "--" ] && break
  case "$arg" in -h|--help) usage; exit 0 ;; esac
done

here="$(cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)" || die_internal "no se pudo resolver la carpeta del blueprint"

dry_run=0; diff_mode=0; recover_names=0; api=1; update_gitignore=0; adapters_opt="$DEFAULT_ADAPTERS"; stack=""
declare -A seen=()
positionals=()
once() { [ -n "${seen[$1]:-}" ] && die_usage "la opción $1 se repite"; seen[$1]=1; }

while [ $# -gt 0 ]; do
  case "$1" in
    --) shift; positionals+=("$@"); break ;;
    -n|--dry-run) once --dry-run; dry_run=1 ;;
    --diff) once --diff; diff_mode=1 ;;
    --no-api|--sin-api) once --no-api; api=0 ;;
    --update-gitignore) once --update-gitignore; update_gitignore=1 ;;
    --adapters|--stack)
      once "$1"
      [ $# -ge 2 ] || die_usage "$1 necesita un valor"
      if [ "$1" = --adapters ]; then adapters_opt="$2"; else stack="$2"; seen[stack-value]=1; fi
      shift ;;
    --adapters=*) once --adapters; adapters_opt="${1#*=}" ;;
    --stack=*) once --stack; stack="${1#*=}"; seen[stack-value]=1 ;;
    -?*) die_usage "opción desconocida: $1" ;;
    *) positionals+=("$1") ;;
  esac
  shift
done

if [ "$diff_mode" = 1 ]; then
  [ "$dry_run" = 0 ] || die_usage "--diff no escribe nada: no hace falta --dry-run"
  [ "$update_gitignore" = 0 ] || die_usage "--diff no escribe nada: --update-gitignore no aplica"
  case ${#positionals[@]} in
    1) positionals+=("(proyecto)" "(sin descripción)"); recover_names=1 ;;
    3) ;;
    *) die_usage "con --diff se espera <destino> (y, opcionales, <nombre> <descripción>); llegaron ${#positionals[@]}" ;;
  esac
fi
if [ ${#positionals[@]} -eq 4 ]; then
  die_usage "sobra un argumento; el stack ya no es posicional: usa --stack ${positionals[3]}"
elif [ ${#positionals[@]} -ne 3 ]; then
  die_usage "se esperan 3 argumentos (<destino> <nombre> <descripción>) y llegaron ${#positionals[@]}"
fi
dest_arg="${positionals[0]}"; name="${positionals[1]}"; desc="${positionals[2]}"
[ -n "$dest_arg" ] || die_usage "el destino está vacío"

check_text() {  # $1 = etiqueta, $2 = valor
  [ -n "${2//[[:space:]]/}" ] || die_usage "$1 está vacío"
  case "$2" in *[[:cntrl:]]*) die_usage "$1 tiene caracteres de control (salto de línea, retorno o tabulador)" ;; esac
}
check_text "el nombre" "$name"
check_text "la descripción" "$desc"

# --diff: las opciones salen de .blueprint/version del destino; una opción explícita manda (spec 0005 §2).
overrides=(); reg_version=""
if [ "$diff_mode" = 1 ]; then
  vf="$dest_arg/$VERSION_REL"
  { [ -d "$dest_arg" ] && [ ! -L "$dest_arg/.blueprint" ] && [ -f "$vf" ] && [ ! -L "$vf" ]; } \
    || die_dest "no tiene $VERSION_REL: instala primero con ./install.sh <destino> <nombre> <descripción>"
  reg_get() { grep -m1 "^$1=" -- "$vf" 2>/dev/null | cut -d= -f2-; }
  reg_version="$(reg_get version)"; reg_adapters="$(reg_get adapters)"; reg_stack="$(reg_get stack)"; reg_api="$(reg_get api)"
  [ "$reg_stack" = none ] && reg_stack=""
  if [ -z "${seen[--adapters]:-}" ]; then
    [ -n "$reg_adapters" ] && adapters_opt="$reg_adapters"
  elif [ "$adapters_opt" != "$reg_adapters" ]; then
    overrides+=("--adapters $adapters_opt (registrada: ${reg_adapters:-ninguna})")
  fi
  if [ -z "${seen[--stack]:-}" ]; then
    [ -n "$reg_stack" ] && { stack="$reg_stack"; seen[stack-value]=1; }
  elif [ "$stack" != "$reg_stack" ]; then
    overrides+=("--stack $stack (registrada: ${reg_stack:-ninguno})")
  fi
  if [ -z "${seen[--no-api]:-}" ]; then
    [ "$reg_api" = no ] && api=0
  elif [ "$reg_api" != no ]; then
    overrides+=("--no-api (registrada: api=${reg_api:-?})")
  fi
fi

adapters=()
[ -n "$adapters_opt" ] || die_usage "--adapters está vacío; válidos: ${ALL_ADAPTERS[*]}"
IFS=',' read -r -a requested <<<"$adapters_opt"
case "$adapters_opt" in *,|,*|*,,*) die_usage "--adapters tiene un elemento vacío; válidos: ${ALL_ADAPTERS[*]}" ;; esac
for adapter in "${requested[@]}"; do
  case " ${ALL_ADAPTERS[*]} " in *" $adapter "*) ;; *) die_usage "adaptador desconocido: $adapter; válidos: ${ALL_ADAPTERS[*]}" ;; esac
  case " ${adapters[*]} " in *" $adapter "*) die_usage "el adaptador $adapter se repite" ;; esac
  adapters+=("$adapter")
done

stacks=()
for d in "$here"/stacks/*/; do [ -d "$d" ] && stacks+=("$(basename -- "$d")"); done
if [ -n "${seen[stack-value]:-}" ]; then
  case " ${stacks[*]} " in
    *" $stack "*) [ -n "$stack" ] || die_usage "--stack está vacío; disponibles: ${stacks[*]}" ;;
    *) die_usage "stack desconocido: ${stack:-(vacío)}; disponibles: ${stacks[*]}" ;;
  esac
fi

# --- 2. Blueprint y VERSION ---------------------------------------------------

read_version() {
  local file="$here/VERSION" content bytes LC_ALL=C
  [ -f "$file" ] || die_internal "no existe el archivo VERSION del blueprint"
  bytes="$(wc -c <"$file")" || die_internal "no se pudo leer VERSION"
  IFS= read -r -d '' content <"$file"
  [ "${#content}" -eq "$bytes" ] || die_internal "VERSION tiene caracteres nulos"
  content="${content%$'\n'}"
  [ -n "${content//[[:space:]]/}" ] || die_internal "VERSION está vacío"
  [[ "$content" =~ $SEMVER_RE ]] || die_internal "VERSION no tiene una versión SemVer 2.0.0 válida (una sola línea, sin «v», espacios ni ceros a la izquierda)"
  version="$content"
}
read_version
for part in core adapters tools quality-gates; do
  [ -d "$here/$part" ] || die_internal "el blueprint está incompleto: falta $part/"
done

# --- 3. Destino ---------------------------------------------------------------

if [ -e "$dest_arg" ] || [ -L "$dest_arg" ]; then
  [ -d "$dest_arg" ] || die_dest "existe y no es una carpeta"
  R="$(cd -P -- "$dest_arg" && pwd -P)" || die_dest "no se puede entrar a la carpeta"
  [ "$diff_mode" = 1 ] || { [ -w "$R" ] && [ -x "$R" ]; } || die_dest "no tiene permisos de escritura"
  dest_exists=1
else
  case "$dest_arg" in /*) abs="$dest_arg" ;; *) abs="$PWD/$dest_arg" ;; esac
  missing=""
  ancestor="$abs"
  while [ ! -e "$ancestor" ] && [ ! -L "$ancestor" ]; do
    component="$(basename -- "$ancestor")"
    case "$component" in .|..) die_dest "la ruta tiene «.» o «..» en una parte que no existe" ;; esac
    missing="$component${missing:+/$missing}"
    ancestor="$(dirname -- "$ancestor")"
  done
  [ -d "$ancestor" ] && [ -w "$ancestor" ] && [ -x "$ancestor" ] \
    || die_dest "la carpeta más cercana que existe no es una carpeta con permiso de escritura"
  R="$(cd -P -- "$ancestor" && pwd -P)" || die_dest "no se puede entrar a la carpeta más cercana"
  R="${R%/}/$missing"
  dest_exists=0
fi
case "$R/" in "$here/"*) die_dest "es o está dentro de la carpeta del blueprint" ;; esac

# --- 4. Plan --------------------------------------------------------------------

work=""; current_tmp=""
# shellcheck disable=SC2317  # se llama desde el trap
cleanup() {
  [ -n "$current_tmp" ] && rm -f -- "$current_tmp"
  [ -n "$work" ] && rm -rf -- "$work"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
work="$(mktemp -d "${TMPDIR:-/tmp}/blueprint-install.XXXXXX" 2>/dev/null)" || { work=""; die_internal "no se pudo crear la carpeta temporal"; }

created=(); omitted=(); pending=(); modified=(); warnings=(); renamed_skip=()
plan_rel=(); plan_staged=()          # archivos por crear
pending_add() { pending+=("$1: $2"); }

valid_date() {  # AAAA-MM-DD de calendario
  [[ "$1" =~ ^([0-9]{4})-([0-9]{2})-([0-9]{2})$ ]] || return 1
  local y=$((10#${BASH_REMATCH[1]})) m=$((10#${BASH_REMATCH[2]})) d=$((10#${BASH_REMATCH[3]})) max
  [ "$m" -ge 1 ] && [ "$m" -le 12 ] || return 1
  case "$m" in 1|3|5|7|8|10|12) max=31 ;; 4|6|9|11) max=30 ;;
    *) if [ $((y % 4)) -eq 0 ] && { [ $((y % 100)) -ne 0 ] || [ $((y % 400)) -eq 0 ]; }; then max=29; else max=28; fi ;;
  esac
  [ "$d" -ge 1 ] && [ "$d" -le "$max" ]
}

# Recorre una ruta relativa desde R sin seguir enlaces (spec §7.8). Deja en
# path_state: «missing», «file» o «pending», con path_reason y, para crear,
# path_writable_dir (la carpeta existente más profunda).
inspect_path() {
  local rel="$1" cur="$R" prefix="" comp
  local -a parts
  IFS='/' read -r -a parts <<<"$rel"
  path_reason=""; path_writable_dir="$R"
  if [ "$dest_exists" = 0 ] && [ ! -e "$R" ]; then path_state=missing; return; fi
  local last=$(( ${#parts[@]} - 1 )) i
  for ((i = 0; i < last; i++)); do
    comp="${parts[i]}"; cur="$cur/$comp"; prefix="${prefix:+$prefix/}$comp"
    if [ -L "$cur" ]; then path_state=pending; path_reason="la ruta pasa por un enlace simbólico (\`$prefix\`)"; return
    elif [ -e "$cur" ]; then
      [ -d "$cur" ] || { path_state=pending; path_reason="\`$prefix\` es un archivo"; return; }
      path_writable_dir="$cur"
    else path_state=missing; return
    fi
  done
  cur="$cur/${parts[last]}"
  if [ -L "$cur" ]; then path_state=pending; path_reason="es un enlace simbólico"
  elif [ -d "$cur" ]; then path_state=pending; path_reason="la ruta es una carpeta"
  elif [ -f "$cur" ]; then path_state="file"
  elif [ -e "$cur" ]; then path_state=pending; path_reason="no es un archivo regular"
  else path_state=missing
  fi
}

esc() { printf '%s' "$1" | sed -e 's/[\\&|/]/\\&/g'; }
# --diff sin <nombre>: se recuperan de AGENTS.md del proyecto (línea 1 y la de la descripción en la
# plantilla), para que las plantillas sin tocar no salgan como diferencias (spec 0005 §10).
names_note=""
if [ "$recover_names" = 1 ] && [ -f "$R/AGENTS.md" ] && [ ! -L "$R/AGENTS.md" ]; then
  first="$(head -n1 -- "$R/AGENTS.md")"
  if [[ "$first" == "# AGENTS.md: "* ]] && [ -n "${first#"# AGENTS.md: "}" ]; then
    name="${first#"# AGENTS.md: "}"
    desc_line="$(grep -n -x -F -- '{{DESCRIPTION}}' "$here/core/AGENTS.md" | head -n1 | cut -d: -f1)"
    [ -n "$desc_line" ] && candidate="$(sed -n "${desc_line}p" -- "$R/AGENTS.md")" && [ -n "$candidate" ] && desc="$candidate"
    names_note="Nombre y descripción: tomados de AGENTS.md"
  fi
fi
name_esc="$(esc "$name")"; desc_esc="$(esc "$desc")"
# Marcas de API: <!-- if:api --> por línea (Markdown) y el bloque «# >>> if:api» … «# <<< if:api» (YAML).
if [ "$api" = 1 ]; then
  api_expr=(-e 's| *<!-- if:api -->||' -e '/^# >>> if:api$/d' -e '/^# <<< if:api$/d')
else
  api_expr=(-e '/<!-- if:api -->/d' -e '/^# >>> if:api$/,/^# <<< if:api$/d')
fi
code_paths=""
if [ -n "$stack" ] && [ -f "$here/stacks/$stack/code-paths" ]; then
  code_paths="$(grep -m1 -v '^[[:space:]]*$' "$here/stacks/$stack/code-paths")"
fi
if [ "$diff_mode" = 1 ] && [ -f "$R/$WORKFLOW_REL" ] && [ ! -L "$R/$WORKFLOW_REL" ]; then
  # El workflow lleva el CODE_PATHS del proyecto: se usa el suyo para que no salga como diferencia (spec 0005 §3).
  own_paths="$(grep -m1 -E "^  CODE_PATHS: '.*'\$" -- "$R/$WORKFLOW_REL" | sed -E "s/^  CODE_PATHS: '(.*)'\$/\1/")"
  [ -n "$own_paths" ] && code_paths="$own_paths"
fi
code_paths_esc="$(esc "$code_paths")"

is_template() {
  local ext="${1##*.}"
  [ "$ext" != "$1" ] && case " $TEMPLATE_EXTENSIONS " in *" $ext "*) return 0 ;; esac
  return 1
}

stage_template() {  # $1 = origen, $2 = destino temporal, $3 = fecha
  mkdir -p -- "$(dirname -- "$2")" || return 1
  if is_template "$1"; then
    sed -e "s|{{PROJECT}}|$name_esc|g" -e "s|{{DESCRIPTION}}|$desc_esc|g" -e "s|{{DATE}}|$3|g" \
      -e "s|{{CODE_PATHS}}|$code_paths_esc|g" "${api_expr[@]}" <"$1" >"$2" || return 1
  else
    cp -- "$1" "$2" || return 1
  fi
  chmod --reference="$1" -- "$2"
}

stage_copy() {  # $1 = origen, $2 = destino temporal (sin procesar)
  mkdir -p -- "$(dirname -- "$2")" && cp -- "$1" "$2" && chmod --reference="$1" -- "$2"
}

# Lista los archivos de una carpeta del blueprint, sin artefactos temporales (spec §7.4).
list_sources() {
  (cd -- "$1" && find . \( -type d \( -name __pycache__ -o -name .pytest_cache -o -name .mypy_cache \
      -o -name .ruff_cache -o -name node_modules \) -prune \) -o \( -type f ! -name '*.pyc' ! -name '*.pyo' \
      ! -name .DS_Store ! -name '*.swp' ! -name '*~' ! -name .coverage -print \)) | sed 's|^\./||' | LC_ALL=C sort
}

# --- 4a. Fecha de la primera instalación (spec §7.5) ---------------------------

install_date=""
version_line_date() {  # fecha de installed= en .blueprint/version, si se puede usar
  inspect_path "$VERSION_REL"
  [ "$path_state" = file ] || return 1
  local line value
  line="$(grep -m1 '^installed=' -- "$R/$VERSION_REL" 2>/dev/null)" || return 1
  value="${line#installed=}"
  valid_date "$value" || return 1
  printf '%s' "$value"
}
adr_date() {  # fecha recuperable del ADR 0001: coincide con la plantilla salvo su campo de fecha
  local template="$here/core/$ADR_REL" number line candidate
  number="$(grep -n -x -F -- '- **Fecha:** {{DATE}}' "$template" | head -n1 | cut -d: -f1)"
  [ -n "$number" ] || return 1
  line="$(sed -n "${number}p" -- "$R/$ADR_REL")"
  [[ "$line" == "- **Fecha:** "* ]] || return 1
  candidate="${line#- \*\*Fecha:\*\* }"
  valid_date "$candidate" || return 1
  stage_template "$template" "$work/adr-check" "$candidate" || return 1
  cmp -s -- "$work/adr-check" "$R/$ADR_REL" || return 1
  printf '%s' "$candidate"
}
if install_date="$(version_line_date)"; then :
else
  install_date=""
  inspect_path "$ADR_REL"
  if [ "$path_state" = file ]; then
    if install_date="$(adr_date)"; then
      warnings+=("fecha de instalación recuperada del ADR 0001 ($install_date)")
    else
      install_date=""
      warnings+=("no se pudo recuperar la fecha del ADR 0001; se usa la de hoy")
    fi
  fi
fi
[ -n "$install_date" ] || install_date="$(date +%F)"
valid_date "$install_date" || die_internal "la fecha de hoy no es válida"

# --- 4a'. Nombres anteriores (install-aliases.tsv, spec 0005) ---------------------

aliases_cur=(); aliases_old=()
if [ -f "$here/$ALIASES_REL" ]; then
  while IFS=$'\t' read -r cur old; do
    case "$cur" in ''|'#'*) continue ;; esac
    [ -n "$old" ] && { aliases_cur+=("$cur"); aliases_old+=("$old"); }
  done <"$here/$ALIASES_REL"
fi
alias_for() {  # nombre anterior presente en el destino para $1, si lo hay
  local rel="$1" i cur old match
  [ -d "$R" ] || return 1
  for i in "${!aliases_cur[@]}"; do
    cur="${aliases_cur[i]}"; old="${aliases_old[i]}"
    if [ "$rel" = "$cur" ]; then
      if [[ "$old" == *'*'* ]]; then
        match="$(cd -- "$R" && compgen -G "$old" | LC_ALL=C sort | head -n1)"
        [ -n "$match" ] && { printf '%s' "$match"; return 0; }
      elif [ -e "$R/$old" ] && [ ! -L "$R/$old" ]; then printf '%s' "$old"; return 0
      fi
    elif [[ "$rel" == "$cur/"* ]] && [ -d "$R/$old" ] && [ ! -L "$R/$old" ]; then
      printf '%s/' "$old"; return 0
    fi
  done
  return 1
}

# --- 4b. Archivos del blueprint, procesados en la carpeta temporal --------------

staged="$work/files"
declare -A source_of=()   # ruta relativa → archivo del blueprint (para sugerir cp en --diff)
add_items() {  # $1 = carpeta origen, $2 = prefijo destino, $3 = template|copy
  local rel
  while IFS= read -r rel; do
    [ -n "$rel" ] || continue
    [ "$2$rel" = ".gitignore.blueprint" ] && continue
    if [ "$api" = 0 ] && [[ "$2$rel" == docs/contract/* ]]; then continue; fi
    source_of["$2$rel"]="$1/$rel"
    if [ "$3" = template ]; then stage_template "$1/$rel" "$staged/$2$rel" "$install_date"
    else stage_copy "$1/$rel" "$staged/$2$rel"; fi || die_internal "no se pudo preparar $2$rel"
  done < <(list_sources "$1")
}
add_items "$here/core" "" template
is_native() { case " ${NATIVE_ADAPTERS[*]} " in *" $1 "*) return 0 ;; esac; return 1; }
for adapter in "${adapters[@]}"; do
  is_native "$adapter" && continue
  add_items "$here/adapters/$adapter" "" template
done
tools=("${TOOLS_ALWAYS[@]}")
[ "$api" = 1 ] && tools+=("${TOOLS_API[@]}")
for tool in "${tools[@]}"; do
  [ -f "$here/tools/$tool" ] || die_internal "el blueprint está incompleto: falta tools/$tool"
  source_of[".blueprint/tools/$tool"]="$here/tools/$tool"
  stage_copy "$here/tools/$tool" "$staged/.blueprint/tools/$tool" || die_internal "no se pudo preparar $tool"
done
[ -f "$here/$WORKFLOW_SRC" ] || die_internal "el blueprint está incompleto: falta $WORKFLOW_SRC"
stage_template "$here/$WORKFLOW_SRC" "$staged/$WORKFLOW_REL" "$install_date" || die_internal "no se pudo preparar $WORKFLOW_REL"
if [ "$diff_mode" = 1 ] && [ -f "$R/$WORKFLOW_REL" ] && [ ! -L "$R/$WORKFLOW_REL" ]; then
  # Como CODE_PATHS: la ruta del contrato que use el proyecto es suya, no una diferencia (spec 0005 §11).
  contract_re='^[[:space:]]+run: \.blueprint/tools/check-contract\.sh "\$BASE" "\$HEAD"( .*)?$'
  own_line="$(grep -m1 -E "$contract_re" -- "$R/$WORKFLOW_REL")"
  if [ -n "$own_line" ]; then
    sed -i -E "s|$contract_re|$(esc "$own_line")|" -- "$staged/$WORKFLOW_REL" || die_internal "no se pudo preparar $WORKFLOW_REL"
  fi
fi
[ -n "$stack" ] && add_items "$here/stacks/$stack" ".blueprint/stack/" copy

# Las skills nombran rutas de docs/: si el proyecto usa nombres anteriores, se adaptan a los suyos
# (spec 0005 §12). Solo pares sin patrón cuyo nombre anterior existe; en el orden de la tabla.
if [ -d "$staged/.claude/skills" ]; then
  for i in "${!aliases_cur[@]}"; do
    cur="${aliases_cur[i]}"; old="${aliases_old[i]}"
    [[ "$old" == *'*'* ]] && continue
    [ -e "$R/$old" ] && [ ! -L "$R/$old" ] || continue
    while IFS= read -r skill; do
      sed -i "s#${cur//./\\.}#$(esc "$old")#g" -- "$skill" || die_internal "no se pudo adaptar $skill"
    done < <(find "$staged/.claude/skills" -type f -name '*.md')
  done
fi

unreplaced="$(cd -- "$staged" && grep -rlE '\{\{[A-Z][A-Z_]*\}\}' -- . 2>/dev/null | grep -v '^\./\.blueprint/stack/' | head -n1)"
[ -z "$unreplaced" ] || die_internal "quedó una marca sin reemplazar en ${unreplaced#./}"

gitignore_lines=()
while IFS= read -r line; do
  case "$line" in ''|'#'*) continue ;; esac
  gitignore_lines+=("$line")
done <"$here/core/.gitignore.blueprint"

{
  printf '# Generado por install.sh del AI Development Blueprint. No lo edites a mano.\n'
  printf 'version=%s\ninstalled=%s\n' "$version" "$install_date"
  (IFS=,; printf 'adapters=%s\n' "${adapters[*]}")
  printf 'stack=%s\napi=%s\n' "${stack:-none}" "$([ "$api" = 1 ] && echo yes || echo no)"
} >"$work/version"

# --- 4b (solo --diff). Clasificar contra el destino, reportar y terminar (spec 0005)

is_owned() {
  local prefix
  for prefix in "${OWNED_PREFIXES[@]}"; do [[ "$1" == "$prefix"* ]] && return 0; done
  case " ${OWNED_FILES[*]} $VERSION_REL " in *" $1 "*) return 0 ;; esac
  return 1
}

if [ "$diff_mode" = 1 ]; then
  up_to_date=0; stack_removed=0; new_items=(); renamed=(); updatable=(); project=(); updatable_rel=(); updatable_src=()
  classify() {  # $1 = ruta relativa, $2 = archivo preparado
    local rel="$1" prepared="$2" old
    inspect_path "$rel"
    case "$path_state" in
      missing)
        if [[ "$rel" == .blueprint/stack/* ]] && [ ! -e "$R/.blueprint/stack" ]; then
          stack_removed=$((stack_removed + 1))   # se revisan y se borran (README): no son nuevos
        elif old="$(alias_for "$rel")"; then renamed+=("$rel → $old"); else new_items+=("$rel"); fi ;;
      file)
        if cmp -s -- "$prepared" "$R/$rel"; then up_to_date=$((up_to_date + 1))
        elif is_owned "$rel"; then
          if [ "$rel" = ".claude/settings.json" ]; then updatable+=("$rel (revisa: puede tener permisos propios)")
          else updatable+=("$rel"); fi
          updatable_rel+=("$rel"); updatable_src+=("$prepared")
        else project+=("$rel"); fi ;;
      pending) project+=("$rel: $path_reason") ;;
    esac
  }
  while IFS= read -r rel; do
    classify "$rel" "$staged/$rel"
  done < <(cd -- "$staged" && find . -type f | sed 's|^\./||' | LC_ALL=C sort)
  classify "$VERSION_REL" "$work/version"
  inspect_path ".gitignore"
  if [ "$path_state" = file ]; then
    missing_lines=0
    for line in "${gitignore_lines[@]}"; do grep -qxF -- "$line" "$R/.gitignore" || missing_lines=$((missing_lines + 1)); done
    [ "$missing_lines" -eq 0 ] || project+=(".gitignore: faltan $missing_lines líneas del blueprint (./install.sh --update-gitignore las agrega)")
  elif [ "$path_state" = missing ]; then new_items+=(".gitignore")
  fi

  section() {  # $1 = título, resto = elementos
    local title="$1"; shift
    printf '%s (%d):\n' "$title" "$#"
    [ $# -gt 0 ] && printf '  %s\n' "$@"
    return 0
  }
  echo "DIFERENCIAS (--diff): no se escribió nada en el destino."
  echo "Destino: $dest_arg"
  shown_adapters="$(printf '%s, ' "${adapters[@]}")"
  echo "Blueprint $version · Adaptadores: ${shown_adapters%, } · Stack: ${stack:-ninguno} · API: $([ "$api" = 1 ] && echo sí || echo no)"
  echo "Versión instalada: ${reg_version:-desconocida} · disponible: $version"
  echo "Opciones: tomadas de $VERSION_REL"
  [ -n "$names_note" ] && echo "$names_note"
  [ ${#overrides[@]} -gt 0 ] && printf '  la línea de comandos manda: %s\n' "${overrides[@]}"
  echo
  echo "Al día: $up_to_date archivos"
  [ "$stack_removed" -gt 0 ] && echo "Ejemplos del stack: no están en el proyecto ($stack_removed archivos de .blueprint/stack/); se borran después de revisarlos, no hace falta nada"
  section "Nuevos" "${new_items[@]}"
  section "Con otro nombre" "${renamed[@]}"
  section "Actualizables" "${updatable[@]}"
  section "Del proyecto" "${project[@]}"
  section "Avisos" "${warnings[@]}"
  if [ ${#updatable_rel[@]} -gt 0 ]; then
    echo
    echo "Cambios en los archivos del blueprint (desde la carpeta del proyecto):"
    for i in "${!updatable_rel[@]}"; do
      rel="${updatable_rel[i]}"; src="${source_of[$rel]:-}"
      echo
      if [ -n "$src" ] && cmp -s -- "$src" "${updatable_src[i]}"; then
        printf '# %s: cp "%s" "%s"\n' "$rel" "$src" "$rel"
      else
        printf '# %s: lleva datos del proyecto; aplica el diff a mano\n' "$rel"
      fi
      diff -u --label "a/$rel" --label "b/$rel" -- "$R/$rel" "${updatable_src[i]}" || true
    done
  fi
  echo
  echo "Siguiente:"
  echo "  1. Actualizables: copia o aplica cada cambio de arriba. Revisa antes .claude/settings.json."
  echo "  2. Nuevos: ./install.sh <mismas opciones> <destino> <nombre> <descripción> los crea sin tocar lo demás."
  echo "  3. «Con otro nombre» y «Del proyecto» no necesitan nada."
  [ ${#new_items[@]} -eq 0 ] && [ ${#updatable_rel[@]} -eq 0 ] && exit 0
  exit 1
fi

# --- 4c. Acción por archivo (spec §7.3) -----------------------------------------

perm_errors=()
plan_file() {  # $1 = ruta relativa, $2 = archivo preparado
  local rel="$1" source="$2"
  inspect_path "$rel"
  case "$path_state" in
    pending) pending_add "$rel" "$path_reason" ;;
    file)
      if cmp -s -- "$source" "$R/$rel"; then omitted+=("$rel")
      else pending_add "$rel" "ya existe con contenido distinto"; fi ;;
    missing)
      local old
      if old="$(alias_for "$rel")"; then renamed_skip+=("$rel → $old"); return; fi   # spec 0005 §12
      if [ -e "$path_writable_dir" ] && { [ ! -w "$path_writable_dir" ] || [ ! -x "$path_writable_dir" ]; }; then
        local where="${path_writable_dir#"$R"}"; where="${where#/}"
        case " ${perm_errors[*]} " in *" ${where:-.} "*) ;; *) perm_errors+=("${where:-.}") ;; esac
      fi
      plan_rel+=("$rel"); plan_staged+=("$source") ;;
  esac
}

while IFS= read -r rel; do
  plan_file "$rel" "$staged/$rel"
done < <(cd -- "$staged" && find . -type f | sed 's|^\./||' | LC_ALL=C sort)

# .gitignore: se crea si no existe; si existe, solo se le agregan líneas con --update-gitignore.
gitignore_missing=()
printf '%s\n' "${gitignore_lines[@]}" >"$work/gitignore"
inspect_path ".gitignore"
case "$path_state" in
  pending) pending_add ".gitignore" "$path_reason" ;;
  missing) plan_file ".gitignore" "$work/gitignore" ;;
  file)
    for line in "${gitignore_lines[@]}"; do
      grep -qxF -- "$line" "$R/.gitignore" || gitignore_missing+=("$line")
    done
    if [ ${#gitignore_missing[@]} -eq 0 ]; then
      cmp -s -- "$work/gitignore" "$R/.gitignore" && omitted+=(".gitignore")
    else
      list="$(printf '%s, ' "${gitignore_missing[@]}")"; list="${list%, }"
      if [ "$update_gitignore" = 0 ]; then
        pending_add ".gitignore" "faltan ${#gitignore_missing[@]} líneas ($list); usa --update-gitignore"
        gitignore_missing=()
      elif [ "$(stat -c %h -- "$R/.gitignore")" -ne 1 ]; then
        pending_add ".gitignore" "tiene $(stat -c %h -- "$R/.gitignore") enlaces duros; no se modifica"
        gitignore_missing=()
      elif [ ! -w "$R/.gitignore" ]; then
        pending_add ".gitignore" "sin permiso de escritura; no se modifica"
        gitignore_missing=()
      else
        modified+=(".gitignore: ${#gitignore_missing[@]} líneas agregadas")
      fi
    fi ;;
esac

plan_file "$VERSION_REL" "$work/version"
inspect_path "$VERSION_REL"
if [ "$path_state" = file ]; then
  reg() { grep -m1 "^$1=" -- "$R/$VERSION_REL" 2>/dev/null | cut -d= -f2-; }
  registered="--adapters $(reg adapters)"
  r_stack="$(reg stack)"; [ -n "$r_stack" ] && [ "$r_stack" != none ] && registered="$registered --stack $r_stack"
  [ "$(reg api)" = no ] && registered="$registered --no-api"
  current="--adapters $(IFS=,; echo "${adapters[*]}")"
  [ -n "$stack" ] && current="$current --stack $stack"
  [ "$api" = 0 ] && current="$current --no-api"
  [ "$registered" = "$current" ] || warnings+=("opciones distintas a las registradas en $VERSION_REL: la instalación usó «$registered»; para actualizar, usa las mismas o ./install.sh --diff")
fi
for item in "${omitted[@]}"; do
  if [ "$item" = "$VERSION_REL" ]; then
    warnings+=("el blueprint ya está instalado (versión $version, desde $install_date)")
  fi
done

[ ${#perm_errors[@]} -eq 0 ] || die_dest "sin permiso de escritura en: ${perm_errors[*]}"

# --- 4d. Revisiones de configuración (spec §7.6) ---------------------------------

case " ${adapters[*]} " in
  *" claude "*)
    inspect_path "CLAUDE.md"
    if [ "$path_state" = file ] && ! grep -qx '@AGENTS\.md[[:space:]]*' -- "$R/CLAUDE.md"; then
      pending_add "CLAUDE.md" "no importa AGENTS.md"
    fi ;;
esac

inspect_path ".github/workflows/x"
if [ "$path_state" != pending ] && [ -d "$R/.github/workflows" ] && [ ! -L "$R/.github/workflows" ]; then
  for workflow in "$R"/.github/workflows/*.yml "$R"/.github/workflows/*.yaml; do
    [ -f "$workflow" ] && [ ! -L "$workflow" ] || continue
    [ "${workflow#"$R"/}" = "$WORKFLOW_REL" ] && continue   # el propio; si difiere, ya quedó Pendiente
    if grep -qE 'CHANGELOG|check-changelog' -- "$workflow"; then
      pending_add "CI" "posible gate duplicado: ${workflow#"$R"/}"
    fi
  done
fi

if ! command -v git >/dev/null 2>&1; then
  warnings+=("remotos de git: NO EJECUTADO (git no está instalado)")
elif [ -e "$R/.git" ] && [ ! -L "$R/.git" ]; then
  remotes="$(GIT_TERMINAL_PROMPT=0 git -C "$R" config --get-regexp '^remote\..*\.(url|pushurl)$' 2>/dev/null)" || remotes=""
  while IFS=' ' read -r key url; do
    [ -n "$key" ] || continue
    if [[ "$url" =~ ^[Hh][Tt][Tt][Pp][Ss]?://[^/]*@ ]]; then
      remote="${key#remote.}"; remote="${remote%.*}"
      pending_add "git remote «${remote}»" "la URL incluye credenciales (no se muestra); quítalas con git remote set-url"
    fi
  done <<<"$remotes"
  unset remotes url
fi

# --- 5. Escritura ------------------------------------------------------------------

failure=""
make_dirs() {  # crea, de a una y sin -p, las carpetas que faltan hasta $1 (relativa a R)
  local rel="$1" cur="$R" comp
  local -a parts=()
  if [ ! -e "$R" ]; then
    local chain=() p="$R"
    while [ ! -e "$p" ] && [ ! -L "$p" ]; do chain=("$p" "${chain[@]}"); p="$(dirname -- "$p")"; done
    for p in "${chain[@]}"; do
      mkdir -- "$p" 2>/dev/null && [ -d "$p" ] && [ ! -L "$p" ] || return 1
    done
  fi
  [ "$rel" = "." ] && return 0
  IFS='/' read -r -a parts <<<"$rel"
  for comp in "${parts[@]}"; do
    cur="$cur/$comp"
    if [ ! -e "$cur" ] && [ ! -L "$cur" ]; then mkdir -- "$cur" 2>/dev/null || return 1; fi
    [ -d "$cur" ] && [ ! -L "$cur" ] || return 1
  done
}

publish() {  # $1 = ruta relativa, $2 = archivo preparado
  local rel="$1" source="$2" dir physical expected
  inspect_path "$rel"
  if [ "$path_state" != missing ]; then
    [ "$path_state" = pending ] && { pending_add "$rel" "$path_reason (apareció durante la instalación)"; return 0; }
    pending_add "$rel" "apareció durante la instalación; no se sobrescribió"; return 0
  fi
  dir="$(dirname -- "$rel")"
  make_dirs "$dir" || { failure="$rel: no se pudo crear su carpeta"; return 1; }
  expected="$R"; [ "$dir" = "." ] || expected="$R/$dir"
  physical="$(cd -P -- "$expected" 2>/dev/null && pwd -P)"
  [ "$physical" = "$expected" ] || { failure="$rel: la carpeta cambió durante la instalación"; return 1; }
  current_tmp="$(mktemp -- "$expected/.blueprint-install.XXXXXX" 2>/dev/null)" || { current_tmp=""; failure="$rel: no se pudo crear el temporal"; return 1; }
  if ! cat -- "$source" >"$current_tmp" || ! chmod --reference="$source" -- "$current_tmp"; then
    failure="$rel: no se pudo escribir el temporal"; return 1
  fi
  if ! ln -T -- "$current_tmp" "$R/$rel" 2>/dev/null; then
    if [ -e "$R/$rel" ] || [ -L "$R/$rel" ]; then
      rm -f -- "$current_tmp"; current_tmp=""
      pending_add "$rel" "apareció durante la instalación; no se sobrescribió"; return 0
    fi
    failure="$rel: no se pudo publicar el archivo"; return 1
  fi
  rm -f -- "$current_tmp"; current_tmp=""
  created+=("$rel")
}

append_gitignore() {
  local file="$R/.gitignore"
  [ -f "$file" ] && [ ! -L "$file" ] && [ "$(stat -c %h -- "$file")" -eq 1 ] || { failure=".gitignore: cambió durante la instalación"; return 1; }
  if [ -s "$file" ] && [ -n "$(tail -c1 -- "$file")" ]; then printf '\n' >>"$file" || return 1; fi
  printf '%s\n' "${gitignore_missing[@]}" >>"$file" || { failure=".gitignore: no se pudo escribir"; return 1; }
}

if [ "$dry_run" = 1 ]; then
  created=("${plan_rel[@]}")
else
  for i in "${!plan_rel[@]}"; do
    [ "${plan_rel[i]}" = "$VERSION_REL" ] && continue
    publish "${plan_rel[i]}" "${plan_staged[i]}" || break
  done
  if [ -z "$failure" ] && [ ${#gitignore_missing[@]} -gt 0 ]; then
    append_gitignore || { [ -n "$failure" ] || failure=".gitignore: no se pudo escribir"; modified=(); }
  fi
  if [ -z "$failure" ]; then
    for i in "${!plan_rel[@]}"; do
      [ "${plan_rel[i]}" = "$VERSION_REL" ] && { publish "${plan_rel[i]}" "${plan_staged[i]}" || break; }
    done
  fi
  [ -n "$failure" ] && modified=()
fi

# --- 6. Resumen -----------------------------------------------------------------------

section() {  # $1 = título, resto = elementos
  local title="$1"; shift
  printf '%s (%d):\n' "$title" "$#"
  [ $# -gt 0 ] && printf '  %s\n' "$@"
  return 0
}

[ "$dry_run" = 1 ] && echo "SIMULACIÓN (--dry-run): no se escribió nada en el destino."
echo "Destino: $dest_arg"
shown_adapters="$(printf '%s, ' "${adapters[@]}")"
echo "Blueprint $version · Adaptadores: ${shown_adapters%, } · Stack: ${stack:-ninguno} · API: $([ "$api" = 1 ] && echo sí || echo no)"
for adapter in "${adapters[@]}"; do
  is_native "$adapter" && echo "$adapter: lee AGENTS.md de forma nativa; no se instala adaptador."
done
echo
section "Creados" "${created[@]}"
section "Omitidos, idénticos" "${omitted[@]}"
[ ${#renamed_skip[@]} -gt 0 ] && section "Con otro nombre (no se crea)" "${renamed_skip[@]}"
section "Pendientes de revisión" "${pending[@]}"
[ "$update_gitignore" = 1 ] && section "Modificados" "${modified[@]}"
section "Avisos" "${warnings[@]}"
echo

if [ -n "$failure" ]; then
  printf 'install.sh: falló la escritura de %s\n' "$failure" >&2
  printf 'No se registró la instalación (%s). Vuelve a correr el mismo comando: lo ya creado sale como idéntico.\n' "$VERSION_REL" >&2
  exit 1
fi

cat <<NEXT
Siguiente:
  1. Revisa los pendientes: el instalador no toca lo que ya existía.
  2. Llena los <!-- comentarios --> de AGENTS.md (stack, comandos, reglas) y docs/architecture.md.
  3. Revisa $ADR_REL y cámbialo a «Aceptada».
  4. CI: usa .blueprint/tools/check-changelog.sh${stack:+ y toma de .blueprint/stack/ lo que sirva}.
  5. Secretos: git remote -v sin tokens; nada secreto en variables que llegan al navegador.
  6. Primera entrada en docs/sessions/ al terminar la sesión.
NEXT
exit 0
