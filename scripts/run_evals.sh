#!/bin/bash
set -e

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR/backend"

uv sync
uv run pytest tests/unit/test_rag.py tests/integration_test.py
