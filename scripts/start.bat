@echo off
REM Windows 启动后端服务

cd /d "%~dp0..\backend"

if not exist ".venv" (
    echo ❌ 虚拟环境不存在，请先执行 uv sync
    exit /b 1
)

echo 🚀 启动小苏 AI 助手后端服务...
echo 📝 服务地址: http://localhost:8000
echo 📖 API 文档: http://localhost:8000/docs
echo.

call .venv\Scripts\activate.bat
python -m uvicorn xiaosu.api.main:app --host 0.0.0.0 --port 8000 --reload
