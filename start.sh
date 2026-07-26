#!/usr/bin/env bash
# Start the whole app: FastAPI backend on :8000 and Vite frontend on :5173.
# Ctrl-C stops both. Override the Python env with PYTHON_BIN if needed.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
PYTHON_BIN="${PYTHON_BIN:-$HOME/miniconda3/envs/_music/bin}"

if [ ! -x "$PYTHON_BIN/uvicorn" ]; then
  echo "uvicorn not found in $PYTHON_BIN — install backend deps first:" >&2
  echo "  $PYTHON_BIN/pip install -r backend/requirements.txt" >&2
  exit 1
fi

if [ ! -d "$ROOT/frontend/node_modules" ]; then
  echo "frontend/node_modules missing — running npm install first…"
  (cd "$ROOT/frontend" && npm install)
fi

(cd "$ROOT/backend" && exec "$PYTHON_BIN/uvicorn" app.main:app --reload --port 8000) &
BACK_PID=$!

(cd "$ROOT/frontend" && exec npm run dev) &
FRONT_PID=$!

cleanup() {
  kill "$BACK_PID" "$FRONT_PID" 2>/dev/null || true
}
trap cleanup INT TERM EXIT

echo
echo "backend  → http://127.0.0.1:8000  (pid $BACK_PID)"
echo "frontend → http://localhost:5173  (pid $FRONT_PID)"
echo "Ctrl-C stops both."
echo

wait
