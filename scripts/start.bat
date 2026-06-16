@echo off
setlocal

set "ROOT=%~dp0.."
set "BACKEND=%ROOT%\backend"

echo Starting Xiaosu backend...
cd /d "%BACKEND%"

if not exist ".venv" (
    uv venv .venv
)

uv sync
uv run uvicorn xiaosu.api.main:app --host 0.0.0.0 --port 8000 --reload
