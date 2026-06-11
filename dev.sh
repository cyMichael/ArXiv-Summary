#!/usr/bin/env bash
# Run the backend (FastAPI :8000) and frontend (Vite :5173) together.
# Prereqs: `ollama serve` running, and `tectonic` on PATH (see README).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cleanup() { kill 0 2>/dev/null || true; }
trap cleanup EXIT INT TERM

echo "→ Backend  : http://localhost:8000  (docs at /docs)"
echo "→ Frontend : http://localhost:5173"
echo

( cd "$ROOT/backend" && uv run uvicorn app.main:app --reload --port 8000 ) &
( cd "$ROOT/frontend" && npm run dev ) &

wait
