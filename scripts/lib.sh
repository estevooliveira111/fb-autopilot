#!/usr/bin/env bash
# Funções compartilhadas pelos scripts do fb-autos.

# Detecta o sistema: imprime "macos", "ubuntu" ou "unsupported".
# FB_AUTOS_OS força um valor (usado nos testes).
detect_os() {
  if [[ -n "${FB_AUTOS_OS:-}" ]]; then
    echo "$FB_AUTOS_OS"
    return
  fi
  case "$(uname -s)" in
    Darwin) echo macos ;;
    Linux)
      if grep -qiE '^(ID|ID_LIKE)=.*ubuntu' /etc/os-release 2>/dev/null; then
        echo ubuntu
      else
        echo unsupported
      fi
      ;;
    *) echo unsupported ;;
  esac
}

# Mostra o comando e executa (ou só mostra, com DRY_RUN=1).
run() {
  echo "+ $*"
  if [[ "${DRY_RUN:-0}" -eq 0 ]]; then
    "$@"
  fi
}
