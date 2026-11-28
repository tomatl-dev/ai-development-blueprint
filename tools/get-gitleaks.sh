#!/usr/bin/env bash
# Descarga el Gitleaks fijado en gitleaks.env, verifica su SHA-256 y lo deja en <destino>/gitleaks.
#
#   get-gitleaks.sh [<destino>]     (por defecto: <raíz del repo>/.blueprint/bin, ignorada por git)
#
# Mismo camino en local y en CI. Solo Linux x86-64 tiene checksum fijado; en otra
# plataforma, o sin curl, termina en NO EJECUTADO. Si el checksum no coincide, no
# instala nada. Estados y códigos: spec 0002 §3.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source-path=SCRIPTDIR source=gate-lib.sh
. "$here/gate-lib.sh" 2>/dev/null || {
  gate_end() { echo "Resultado: $1"; exit "$2"; }
  gate_pass() { gate_end APROBADO 0; }
  gate_fail() { echo "::error::$1"; gate_end "FALLÓ" 1; }
  gate_not_run() { echo "::error::$1"; gate_end "NO EJECUTADO" 3; }
}

[ $# -le 1 ] || { echo "Uso: get-gitleaks.sh [<destino>]"; gate_end "USO INCORRECTO" 2; }
env_file="$here/gitleaks.env"
[ -f "$env_file" ] || gate_not_run "Falta $env_file con la versión fijada de Gitleaks."
version="$(grep -m1 '^GITLEAKS_VERSION=' "$env_file" | cut -d= -f2)"
sha="$(grep -m1 '^GITLEAKS_SHA256_LINUX_X64=' "$env_file" | cut -d= -f2)"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] && [[ "$sha" =~ ^[0-9a-f]{64}$ ]] \
  || gate_not_run "gitleaks.env no tiene una versión y un SHA-256 válidos."

if [ $# -eq 1 ]; then
  dest="$1"
else
  dest="$(git rev-parse --show-toplevel 2>/dev/null || pwd)/.blueprint/bin"
fi

if [ -x "$dest/gitleaks" ] && [ "$("$dest/gitleaks" version 2>/dev/null)" = "$version" ]; then
  echo "Gitleaks $version ya está en $dest."
  gate_pass
fi

[ "$(uname -s)" = Linux ] && [ "$(uname -m)" = x86_64 ] \
  || gate_not_run "Plataforma $(uname -s)/$(uname -m) sin checksum fijado; instala Gitleaks $version a mano y usa GITLEAKS=<ruta>."
command -v curl >/dev/null 2>&1 || gate_not_run "No está curl: no se pudo descargar Gitleaks."

work="$(mktemp -d)" || gate_not_run "No se pudo crear una carpeta temporal."
trap 'rm -rf -- "$work"' EXIT
asset="gitleaks_${version}_linux_x64.tar.gz"
url="https://github.com/gitleaks/gitleaks/releases/download/v${version}/${asset}"
echo "Descargando Gitleaks $version…"
curl -fsSL --retry 3 -o "$work/$asset" "$url" || gate_not_run "No se pudo descargar $url."
printf '%s  %s\n' "$sha" "$work/$asset" | sha256sum -c --status - \
  || gate_fail "El checksum de $asset no coincide con el fijado en gitleaks.env: no se instaló nada."
tar -xzf "$work/$asset" -C "$work" gitleaks || gate_fail "No se pudo extraer gitleaks de $asset."
mkdir -p -- "$dest" && chmod 755 "$work/gitleaks" && mv -f -- "$work/gitleaks" "$dest/gitleaks" \
  || gate_fail "No se pudo instalar gitleaks en $dest."
echo "Gitleaks $version instalado en $dest (SHA-256 verificado)."
gate_pass
