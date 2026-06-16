#!/bin/bash
set -e

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "Starting Xiaosu backend and frontend..."

cd "$ROOT_DIR/backend"
uv sync
uv run uvicorn xiaosu.api.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

cd "$ROOT_DIR/frontend"
pnpm install --ignore-scripts
pnpm dev &
FRONTEND_PID=$!

trap 'kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true' EXIT

echo "Backend:  http://localhost:8000"
echo "Frontend: http://localhost:3000"
wait
