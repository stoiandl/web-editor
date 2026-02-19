#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

cleanup() {
  echo ""
  echo "Shutting down..."
  kill "$AGENTS_PID" "$SERVER_PID" "$FRONTEND_PID" 2>/dev/null
  wait "$AGENTS_PID" "$SERVER_PID" "$FRONTEND_PID" 2>/dev/null
  echo "Done."
}
trap cleanup EXIT INT TERM

echo "Starting A2A agents service on :9000 ..."
cd backend
poetry run uvicorn app.agents.a2a_app:app --host 0.0.0.0 --port 9000 &
AGENTS_PID=$!

sleep 2

echo "Starting API server on :8000 ..."
poetry run uvicorn app.main:app --host 0.0.0.0 --port 8000 &
SERVER_PID=$!
cd ..

sleep 1

echo "Starting frontend dev server on :5173 ..."
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "=== Services running ==="
echo "  Frontend:    http://localhost:5173"
echo "  API server:  http://localhost:8000"
echo "  ReDoc:       http://localhost:8000/redoc"
echo "  A2A agents:  http://localhost:9000"
echo ""
echo "Press Ctrl+C to stop."

wait
