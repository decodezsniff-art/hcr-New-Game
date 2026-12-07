#!/bin/bash
set -euo pipefail

REPO="https://raw.githubusercontent.com/decodezsniff-art/hcr-New-Game/main"
PREFIX="/usr/local"
STATE_DIR="/etc/hcr-new-game"
INSTALL_BIN="$PREFIX/lib/hcr-server"
INSTALL_CTL="$PREFIX/bin/hcr"
INSTALL_MENU="$PREFIX/bin/hcr-menu"

usage() {
  cat <<USAGE
Uso:
  $0                         Instalar HCR sin activarlo
  $0 --ports 80,8080,8443   Instalar y activar esos puertos -> SSH 22
  $0 --ports 80,8080 --ssh-port 22
  $0 --uninstall             Detener y eliminar los componentes instalados

Opciones:
  --ports LISTA              Puertos HCR separados por comas
  --ssh-port PUERTO          Puerto SSH de destino (por defecto: 22)
  --uninstall                Desinstalar servicios, script y binario
  -h, --help                 Mostrar esta ayuda

El instalador no modifica el firewall. Configura los puertos por separado.
USAGE
}

require_root() {
  if [[ "${EUID}" -ne 0 ]]; then
    echo "Ejecuta este instalador como root o con sudo." >&2
    exit 1
  fi
}

valid_port() {
  local port="$1"
  [[ "$port" =~ ^[0-9]+$ ]] && (( port >= 1 && port <= 65535 ))
}

validate_ports() {
  local list="$1"
  [[ "$list" =~ ^[0-9]+(,[0-9]+)*$ ]] || {
    echo "Lista de puertos inválida: $list" >&2
    exit 1
  }
  declare -A seen=()
  for port in ${list//,/ }; do
    valid_port "$port" || { echo "Puerto fuera de rango: $port" >&2; exit 1; }
    [[ -z "${seen[$port]:-}" ]] || { echo "Puerto repetido: $port" >&2; exit 1; }
    seen[$port]=1
  done
}

fetch() {
  local url="$1" out="$2"
  if command -v curl >/dev/null 2>&1; then
    curl -fL --proto '=https' --tlsv1.2 --retry 2 --connect-timeout 10 --max-time 120 -o "$out" "$url"
  elif command -v wget >/dev/null 2>&1; then
    wget --https-only --timeout=20 --tries=3 -O "$out" "$url"
  else
    echo "Se necesita curl o wget para descargar los componentes." >&2
    exit 1
  fi
}

uninstall() {
  echo "Deteniendo servicios HCR..."
  systemctl disable --now hcr.service >/dev/null 2>&1 || true
  for service_file in /etc/systemd/system/hcr-*.service; do
    [[ -e "$service_file" ]] || continue
    service="$(basename "$service_file" .service)"
    systemctl disable --now "$service" >/dev/null 2>&1 || true
    rm -f "$service_file"
  done
  rm -f /etc/systemd/system/hcr.service
  systemctl daemon-reload
  rm -f "$INSTALL_CTL" "$INSTALL_MENU" "$INSTALL_BIN"
  rm -rf "$STATE_DIR"
  echo "HCR desinstalado. No se modificó el firewall."
}

require_root
PORTS=""
SSH_PORT="22"
UNINSTALL=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --ports)
      [[ -n "${2:-}" ]] || { echo "Falta el valor de --ports" >&2; exit 1; }
      PORTS="$2"
      shift 2
      ;;
    --ssh-port)
      [[ -n "${2:-}" ]] || { echo "Falta el valor de --ssh-port" >&2; exit 1; }
      SSH_PORT="$2"
      shift 2
      ;;
    --uninstall)
      UNINSTALL=true
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Opción desconocida: $1" >&2
      usage
      exit 1
      ;;
  esac
done

if $UNINSTALL; then
  [[ -z "$PORTS" ]] || { echo "No combines --uninstall con --ports" >&2; exit 1; }
  uninstall
  exit 0
fi

valid_port "$SSH_PORT" || { echo "Puerto SSH fuera de rango: $SSH_PORT" >&2; exit 1; }
[[ -z "$PORTS" ]] || validate_ports "$PORTS"

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
mkdir -p "$STATE_DIR" "$PREFIX/bin" "$PREFIX/lib"

if [[ -f "$INSTALL_BIN" ]]; then
  cp -a "$INSTALL_BIN" "$STATE_DIR/hcr-server.backup.$(date +%Y%m%d%H%M%S)"
fi
if [[ -f "$INSTALL_CTL" ]]; then
  cp -a "$INSTALL_CTL" "$STATE_DIR/hcr.backup.$(date +%Y%m%d%H%M%S)"
fi

echo "Descargando hcr-server..."
fetch "$REPO/bin/hcr-server" "$TMP_DIR/hcr-server"
echo "Descargando controlador hcr..."
fetch "$REPO/bin/hcr" "$TMP_DIR/hcr"
echo "Descargando menú HCR..."
fetch "$REPO/bin/hcr-menu" "$TMP_DIR/hcr-menu"

install -m 0755 "$TMP_DIR/hcr-server" "$INSTALL_BIN"
install -m 0755 "$TMP_DIR/hcr" "$INSTALL_CTL"
install -m 0755 "$TMP_DIR/hcr-menu" "$INSTALL_MENU"
printf '%s\n' "$REPO" > "$STATE_DIR/source"
printf '%s\n' "Instalado: $(date -Is)" > "$STATE_DIR/installed-at"

if [[ -n "$PORTS" ]]; then
  echo "Activando puertos: $PORTS -> SSH $SSH_PORT"
  "$INSTALL_CTL" --on --port "$PORTS" --ssh "$SSH_PORT"
else
  echo "HCR instalado pero no activado. Para activarlo:"
  echo "  hcr --on --port 80,8080,8443 --ssh 22"
  echo "  hcr-menu"
fi

echo "Instalación completada. No se modificó el firewall."
