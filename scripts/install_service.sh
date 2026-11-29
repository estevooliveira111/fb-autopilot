#!/usr/bin/env bash
# Deixa o fb-autos rodando em segundo plano: launchd (macOS) ou systemd (Ubuntu).
# Uso: scripts/install_service.sh [--dry-run] [--render | --status | --uninstall]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=scripts/lib.sh
source "$ROOT/scripts/lib.sh"

ACTION=install
DRY_RUN=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --render) ACTION=render ;;
    --status) ACTION=status ;;
    --uninstall) ACTION=uninstall ;;
    -h | --help)
      echo "Uso: $0 [--dry-run] [--render | --status | --uninstall]"
      exit 0
      ;;
    *)
      echo "Opção desconhecida: $arg" >&2
      exit 2
      ;;
  esac
done
export DRY_RUN

OS="$(detect_os)"
UV_BIN="${FB_AUTOS_UV:-$(command -v uv || echo "$HOME/.local/bin/uv")}"
LOG_DIR="$ROOT/logs"
LABEL=com.fbautos
UNIT=fb-autos.service

case "$OS" in
  macos)
    TEMPLATE="$ROOT/service/macos/$LABEL.plist"
    DEST="$HOME/Library/LaunchAgents/$LABEL.plist"
    ;;
  ubuntu)
    TEMPLATE="$ROOT/service/ubuntu/$UNIT"
    DEST="$HOME/.config/systemd/user/$UNIT"
    ;;
  *)
    echo "Sistema não suportado. Use macOS ou Ubuntu." >&2
    exit 1
    ;;
esac

render() {
  sed -e "s|{{PROJECT_DIR}}|$ROOT|g" -e "s|{{UV}}|$UV_BIN|g" -e "s|{{LOG_DIR}}|$LOG_DIR|g" \
    "$TEMPLATE"
}

write_service() {
  run mkdir -p "$LOG_DIR" "$(dirname "$DEST")"
  echo "+ gravar $DEST"
  if [[ "$DRY_RUN" -eq 0 ]]; then
    render >"$DEST"
  fi
}

DOMAIN="gui/$(id -u)"

case "$OS:$ACTION" in
  *:render) render ;;
  macos:install)
    write_service
    run launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
    run launchctl bootstrap "$DOMAIN" "$DEST"
    echo "Serviço instalado. Logs em $LOG_DIR"
    ;;
  macos:status) run launchctl print "$DOMAIN/$LABEL" ;;
  macos:uninstall)
    run launchctl bootout "$DOMAIN/$LABEL" || true
    run rm -f "$DEST"
    ;;
  ubuntu:install)
    write_service
    run systemctl --user daemon-reload
    run systemctl --user enable --now "$UNIT"
    run loginctl enable-linger "$USER"
    echo "Serviço instalado. Logs: journalctl --user -u fb-autos -f  (e $LOG_DIR)"
    ;;
  ubuntu:status) run systemctl --user status "$UNIT" --no-pager ;;
  ubuntu:uninstall)
    run systemctl --user disable --now "$UNIT" || true
    run rm -f "$DEST"
    run systemctl --user daemon-reload
    ;;
esac
