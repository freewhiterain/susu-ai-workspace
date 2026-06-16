@echo off
setlocal

REM Xiaosu AI Assistant - Windows launcher
set "ROOT=%~dp0"
set "BACKEND=%ROOT%backend"
set "FRONTEND=%ROOT%frontend"

echo.
echo ==========================================
echo   Xiaosu AI Assistant - Starting
echo ==========================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3.11+ was not found.
    pause
    exit /b 1
)

uv --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] uv was not found. Install uv first:
    echo https://docs.astral.sh/uv/
    pause
    exit /b 1
)

call pnpm --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] pnpm was not found. Install pnpm first.
    pause
    exit /b 1
)

echo [1/2] Preparing backend...
pushd "%BACKEND%"
if not exist ".venv" (
    uv venv .venv
)
uv sync
if not exist "data" mkdir data
popd

if not exist "%ROOT%logs" mkdir "%ROOT%logs"

echo [2/2] Preparing frontend...
pushd "%FRONTEND%"
if not exist "node_modules" (
    call pnpm install --ignore-scripts
)
popd

echo.
echo Starting backend window...
start "Xiaosu Backend" cmd /k "cd /d ""%BACKEND%"" && uv run uvicorn xiaosu.api.main:app --host 0.0.0.0 --port 8000 --reload"

echo Starting frontend window...
start "Xiaosu Frontend" cmd /k "cd /d ""%FRONTEND%"" && call pnpm dev"

echo.
echo Backend:  http://localhost:8000
echo API docs: http://localhost:8000/docs
echo Frontend: http://localhost:3000
echo.
echo Two terminal windows were opened. Keep them running.
pause
