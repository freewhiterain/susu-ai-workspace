@echo off
:: 小苏 AI 助手启动脚本

echo ====================================
echo 小苏 AI 助手 - 后端启动
echo ====================================

cd backend

if not exist ".venv" (
    echo 虚拟环境不存在，正在创建...
    uv venv .venv
)

echo 激活虚拟环境...
call .venv\Scripts\activate.bat

echo 检查依赖...
uv sync

echo 启动 FastAPI 服务...
uv run uvicorn xiaosu.api.main:app --reload --host 0.0.0.0 --port 8000
