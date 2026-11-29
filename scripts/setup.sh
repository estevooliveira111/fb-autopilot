#!/usr/bin/env bash
# Instala tudo o que o fb-autos precisa, no macOS ou no Ubuntu.
# Uso: scripts/setup.sh [--dry-run]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=scripts/lib.sh
source "$ROOT/scripts/lib.sh"

DRY_RUN=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    -h | --help)
      echo "Uso: $0 [--dry-run]"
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
echo "Sistema detectado: $OS"

case "$OS" in
  macos)
    if [[ "$DRY_RUN" -eq 0 ]] && ! command -v brew >/dev/null; then
      echo "Instale o Homebrew primeiro: https://brew.sh" >&2
      exit 1
    fi
    run brew install --cask android-platform-tools
    run brew install uv git
    ;;
  ubuntu)
    run sudo apt-get update
    run sudo apt-get install -y adb git curl make android-sdk-platform-tools-common
    if [[ "$DRY_RUN" -eq 1 ]] || ! command -v uv >/dev/null; then
      run sh -c 'curl -LsSf https://astral.sh/uv/install.sh | sh'
      export PATH="$HOME/.local/bin:$PATH"
    fi
    run sudo usermod -aG plugdev "$USER"
    run sudo udevadm control --reload-rules
    run sudo udevadm trigger
    echo "Atenção: saia e entre de novo na sessão para o grupo plugdev valer."
    ;;
  *)
    echo "Sistema não suportado. Use macOS ou Ubuntu." >&2
    exit 1
    ;;
esac

cd "$ROOT"
run uv sync
if [[ -d "$ROOT/.git" ]]; then
  run uv run pre-commit install
fi

if [[ "$DRY_RUN" -eq 0 ]] && adb devices | grep -qw device$; then
  run uv run python -m uiautomator2 init
else
  echo "Quando o celular estiver plugado e autorizado, rode: uv run python -m uiautomator2 init"
fi

echo "Pronto. Rode 'make check' para validar."
