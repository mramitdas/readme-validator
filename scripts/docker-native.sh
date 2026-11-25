#!/usr/bin/env bash
# Serve the UI from Docker but run the API natively, so Browse can open the OS
# folder picker. A container has no GUI, which is why the normal stack falls
# back to the in-app folder navigator.
#
#   ./scripts/docker-native.sh          start (idempotent)
#   ./scripts/docker-native.sh --stop   stop the UI container and the backend
set -euo pipefail
cd "$(dirname "$0")/.."

BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${NATIVE_FRONTEND_PORT:-8081}"
PIDFILE="/tmp/swiftgrab-native-backend.pid"
LOGFILE="/tmp/swiftgrab-native-backend.log"
COMPOSE=(docker compose -f docker-compose.native.yml)

if [[ "${1:-}" == "--stop" ]]; then
  "${COMPOSE[@]}" down
  if [[ -f "$PIDFILE" ]]; then
    kill "$(cat "$PIDFILE")" 2>/dev/null || true
    rm -f "$PIDFILE"
  fi
  echo "Native-picker stack stopped."
  exit 0
fi

if [[ ! -x ./env/bin/uvicorn ]]; then
  echo "error: ./env/bin/uvicorn not found. Run ./setup.sh first." >&2
  exit 1
fi

if curl -sf "http://127.0.0.1:$BACKEND_PORT/api/v1/config" >/dev/null; then
  echo "==> Backend already running on 127.0.0.1:$BACKEND_PORT"
else
  echo "==> Starting backend on 127.0.0.1:$BACKEND_PORT (log: $LOGFILE)"
  PYTHONPATH=src ./env/bin/uvicorn main:app --host 127.0.0.1 --port "$BACKEND_PORT" \
    >"$LOGFILE" 2>&1 &
  echo $! >"$PIDFILE"
  for _ in $(seq 1 40); do
    curl -sf "http://127.0.0.1:$BACKEND_PORT/api/v1/config" >/dev/null && break
    sleep 0.5
  done
  if ! curl -sf "http://127.0.0.1:$BACKEND_PORT/api/v1/config" >/dev/null; then
    echo "error: backend did not start; see $LOGFILE" >&2
    exit 1
  fi
fi

echo "==> Building and starting the UI container"
NATIVE_FRONTEND_PORT="$FRONTEND_PORT" "${COMPOSE[@]}" up -d --build

cat <<EOF

  UI (Docker, native folder picker): http://127.0.0.1:$FRONTEND_PORT
  API (host):                        http://127.0.0.1:$BACKEND_PORT
  Normal Docker stack (navigator):   http://localhost:8080  (when running)

  Stop this stack: make docker-native-down
EOF
