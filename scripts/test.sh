#!/bin/bash
set -e

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "== Backend tests =="
cd "$ROOT_DIR/backend"
uv sync
uv run pytest

echo "== Frontend lint/build =="
cd "$ROOT_DIR/frontend"
pnpm install --ignore-scripts
pnpm lint
pnpm build
