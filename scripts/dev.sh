#!/usr/bin/env bash
# `make dev`: run the API and the web UI in two terminal tabs (iTerm2 or
# Terminal.app), auto-installing missing deps and picking free ports.
#
#   ./scripts/dev.sh                    open the tabs
#   TERM_APP=print ./scripts/dev.sh     print the commands instead
#   ./scripts/dev.sh --backend          API only (used by the tabs)
#   ./scripts/dev.sh --frontend         UI only (used by the tabs)
set -euo pipefail
cd "$(dirname "$0")/.."

free_port() {
  local port="$1"
  while lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; do
    port=$((port + 1))
  done
  printf '%s' "$port"
}

shell_quote() { printf "'%s'" "${1//\'/\'\\\'\'}"; }
as_escape() { printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g'; }

case "${1:-launch}" in
  --backend)
    exec env PYTHONPATH=src ./env/bin/uvicorn main:app \
      --host 127.0.0.1 --port "${SWIFTGRAB_BACKEND_PORT:?}" --reload
    ;;
  --frontend)
    cd frontend
    exec env VITE_API_BASE_URL="http://127.0.0.1:${SWIFTGRAB_BACKEND_PORT:?}" \
      npm run dev -- --host 127.0.0.1 --port "${SWIFTGRAB_FRONTEND_PORT:?}" --strictPort
    ;;
esac

if [[ ! -x ./env/bin/uvicorn ]]; then
  echo "==> env/ missing; running ./setup.sh"
  ./setup.sh
fi
if [[ ! -d frontend/node_modules ]]; then
  echo "==> frontend deps missing; running npm install"
  (cd frontend && npm install)
fi

backend_port=8000
frontend_port=3000

root=$(shell_quote "$PWD")
backend_cmd="cd $root && SWIFTGRAB_BACKEND_PORT=$backend_port ./scripts/dev.sh --backend"
frontend_cmd="cd $root && SWIFTGRAB_BACKEND_PORT=$backend_port SWIFTGRAB_FRONTEND_PORT=$frontend_port ./scripts/dev.sh --frontend"

echo "Backend : http://127.0.0.1:$backend_port"
echo "UI      : http://127.0.0.1:$frontend_port"

term_app="${TERM_APP:-}"
if [[ -z "$term_app" ]]; then
  if [[ -d /Applications/iTerm.app ]]; then term_app=iterm; else term_app=terminal; fi
fi

open_iterm() {
  osascript -e "tell application id \"com.googlecode.iterm2\"
    activate
    set w to (create window with default profile)
    tell current session of w to write text \"$(as_escape "$1")\"
    tell w to create tab with default profile
    tell current session of w to write text \"$(as_escape "$2")\"
  end tell"
}

open_terminal() {
  osascript -e "tell application \"Terminal\"
    activate
    do script \"$(as_escape "$1")\"
    do script \"$(as_escape "$2")\" in front window
  end tell"
}

case "$term_app" in
  iterm) open_iterm "$backend_cmd" "$frontend_cmd" || {
    echo "error: could not drive iTerm2 (Automation permission?). Try TERM_APP=print." >&2
    exit 1
  } ;;
  terminal) open_terminal "$backend_cmd" "$frontend_cmd" || {
    echo "error: could not drive Terminal (Automation permission?). Try TERM_APP=print." >&2
    exit 1
  } ;;
  print) printf '\nRun each in its own terminal:\n  %s\n  %s\n' "$backend_cmd" "$frontend_cmd" ;;
  *) echo "error: TERM_APP must be iterm, terminal or print" >&2; exit 1 ;;
esac
