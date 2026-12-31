#!/usr/bin/env bash
# Dev helper: build frontend, ingest KB, run the whole app on :8000.
set -e
cd "$(dirname "$0")"

echo "==> backend deps"
( cd backend && { [ -d .venv ] || python3 -m venv .venv; } && ./.venv/bin/pip install -q -r requirements.txt )

echo "==> frontend build"
( cd frontend && { [ -d node_modules ] || npm install --no-audit --no-fund; } && npm run build )

echo "==> KB ingestion (skips if already indexed)"
( cd backend && ./.venv/bin/python -m app.ingest )

echo "==> starting http://localhost:8000"
( cd backend && exec ./.venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 )
