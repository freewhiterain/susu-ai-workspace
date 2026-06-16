@echo off
REM ==========================================
REM 小苏 AI 助手 - Windows 一键启动脚本
REM ==========================================

echo.
echo ==========================================
echo    小苏 AI 助手 - 启动中
echo ==========================================
echo.

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] 未检测到 Python，请先安装 Python 3.11+
    pause
    exit /b 1
)

REM 检查 uv
uv --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] 未检测到 uv，请先安装 uv 后再运行。
    echo 安装参考：https://docs.astral.sh/uv/
    pause
    exit /b 1
)

REM ========== 启动后端 ==========
echo.
echo [1/2] 启动后端服务...
cd backend

if not exist ".venv" (
    echo [INFO] 首次运行，正在安装依赖...
    uv venv .venv
    call .venv\Scripts\activate.bat
    uv sync
) else (
    call .venv\Scripts\activate.bat
)

REM 确保数据目录存在
if not exist "data" mkdir data
if not exist "data\chroma" mkdir data\chroma
if not exist "..\logs" mkdir ..\logs

echo.
echo 后端 API 文档: http://localhost:8000/docs
echo 按 Ctrl+C 停止服务
echo.

start cmd /k "cd /d %~dp0backend && .venv\Scripts\activate.bat && uvicorn xiaosu.api.main:app --host 0.0.0.0 --port 8000 --reload"

REM ========== 启动前端 ==========
echo.
echo [2/2] 启动前端服务...
cd ..\frontend

if not exist "node_modules" (
    echo [INFO] 首次运行，正在安装依赖...
    pnpm install
)

echo.
echo 前端管理后台: http://localhost:3000
echo 按 Ctrl+C 停止服务
echo.

start cmd /k "cd /d %~dp0frontend && pnpm dev"

echo.
echo ==========================================
echo    启动完成！
echo ==========================================
echo.
echo 后端: http://localhost:8000
echo 前端: http://localhost:3000
echo.
echo 两个终端窗口已打开，请在各窗口中查看日志
echo.
pause
