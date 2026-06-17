"""
小苏 AI 助手后端 API
"""
import os
import sys
import json
import re
from pathlib import Path

# 确保模块路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from contextlib import asynccontextmanager

from xiaosu.config import settings
from xiaosu.core.llm import get_llm_provider, MockProvider
from xiaosu.core.rag import VectorStore, RAGRetriever, get_parser
from xiaosu.core.agent import (
    AgentExecutor,
    EmployeeInfoTool,
    AttendanceTool,
    OrderTool,
    CurrentTimeTool,
)
from xiaosu.core.memory import conv_manager
from xiaosu.api.internal_api import (
    router as internal_router,
    get_employee as internal_get_employee,
    get_attendance as internal_get_attendance,
    get_orders as internal_get_orders,
)
from xiaosu.api.dingtalk_api import router as dingtalk_router


# 全局实例
llm_provider = None
vector_store = None
agent_executor = None
PROJECT_ROOT = Path(__file__).resolve().parents[3]


class SettingsPayload(BaseModel):
    llm_provider: str = "mock"
    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    dingtalk_app_key: str = ""
    dingtalk_app_secret: str = ""
    dingtalk_webhook_secret: str = ""


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期"""
    global llm_provider, vector_store, agent_executor

    # 初始化
    print("正在初始化 LLM Provider...")
    provider_type = os.getenv("LLM_PROVIDER", settings.DEFAULT_LLM_PROVIDER)
    if provider_type == "anthropic":
        api_key = os.getenv("ANTHROPIC_API_KEY") or settings.ANTHROPIC_API_KEY
        model = os.getenv("ANTHROPIC_MODEL") or settings.ANTHROPIC_MODEL
        base_url = None
    else:
        api_key = os.getenv("OPENAI_API_KEY") or settings.OPENAI_API_KEY
        model = os.getenv("OPENAI_MODEL") or settings.OPENAI_MODEL
        base_url = os.getenv("OPENAI_BASE_URL") or settings.OPENAI_BASE_URL

    llm_provider = get_llm_provider(
        provider_type=provider_type,
        api_key=api_key,
        base_url=base_url,
        model=model,
    )

    print("正在初始化向量存储...")
    data_dir = Path(__file__).parent.parent.parent / "data" / "chroma"
    data_dir.mkdir(parents=True, exist_ok=True)

    vector_store = VectorStore(
        persist_directory=str(data_dir),
        collection_name="xiaosu_docs",
        embedding_provider=llm_provider,
    )

    rag_retriever = RAGRetriever(vector_store=vector_store, llm_provider=llm_provider)

    print("正在初始化 Agent...")
    tools = [
        EmployeeInfoTool(api_base_url="http://localhost:8000/api/internal"),
        AttendanceTool(api_base_url="http://localhost:8000/api/internal"),
        OrderTool(api_base_url="http://localhost:8000/api/internal"),
        CurrentTimeTool(),
    ]

    agent_executor = AgentExecutor(
        llm_provider=llm_provider,
        tools=tools,
        rag_retriever=rag_retriever,
    )

    print("小苏 AI 助手启动成功！")

    yield

    # 清理
    if vector_store:
        vector_store.close()
    print("正在关闭...")


app = FastAPI(
    title="小苏 AI 助手 API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(internal_router, prefix="/api")
app.include_router(dingtalk_router)


# ------------------------------
# 健康检查
# ------------------------------

@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "service": "xiaosu-ai"}


@app.post("/api/settings")
async def save_settings(payload: SettingsPayload):
    provider = payload.llm_provider.strip().lower()
    if provider not in {"mock", "openai", "anthropic"}:
        raise HTTPException(status_code=400, detail="Unsupported LLM provider")

    is_openai = provider == "openai"
    is_anthropic = provider == "anthropic"

    env_lines = [
        f"LLM_PROVIDER={provider}",
        f"OPENAI_API_KEY={payload.api_key if is_openai else ''}",
        f"OPENAI_BASE_URL={payload.base_url if is_openai else 'https://api.openai.com/v1'}",
        f"OPENAI_MODEL={payload.model if is_openai else 'gpt-4o-mini'}",
        f"ANTHROPIC_API_KEY={payload.api_key if is_anthropic else ''}",
        f"ANTHROPIC_MODEL={payload.model if is_anthropic else 'claude-3-sonnet-20240229'}",
        "CHROMA_DB_PATH=./data/chroma",
        "CHROMA_COLLECTION_NAME=xiaosu_docs",
        "DATABASE_URL=sqlite:///./data/xiaosu.db",
        f"DINGTALK_APP_KEY={payload.dingtalk_app_key}",
        f"DINGTALK_APP_SECRET={payload.dingtalk_app_secret}",
        f"DINGTALK_WEBHOOK_SECRET={payload.dingtalk_webhook_secret}",
        "BACKEND_HOST=0.0.0.0",
        "BACKEND_PORT=8000",
        "LOG_LEVEL=INFO",
        "INTERNAL_API_BASE_URL=http://localhost:8000/api/internal",
    ]

    env_path = PROJECT_ROOT / ".env"
    env_path.write_text("\n".join(env_lines) + "\n", encoding="utf-8")

    return {
        "success": True,
        "data": {
            "path": str(env_path),
            "restart_required": True,
        },
    }


@app.get("/api/employee/{emp_id}")
async def get_employee_alias(emp_id: str):
    """原题示例兼容路径：员工信息查询。"""
    return await internal_get_employee(emp_id)


@app.get("/api/attendance")
async def get_attendance_alias(
    emp_id: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
):
    """原题示例兼容路径：考勤查询。"""
    return await internal_get_attendance(emp_id=emp_id, start_date=start_date, end_date=end_date)


@app.get("/api/orders")
async def get_orders_alias(
    start_date: str | None = None,
    end_date: str | None = None,
):
    """原题示例兼容路径：订单查询。"""
    return await internal_get_orders(start_date=start_date, end_date=end_date)


# ------------------------------
# 对话接口
# ------------------------------

@app.post("/api/chat")
async def chat(
    message: str,
    user_id: str = "anonymous",
    session_id: str = "default",
):
    """聊天接口"""
    if not agent_executor:
        raise HTTPException(status_code=500, detail="Agent 未初始化")

    history = conv_manager.get_conversation_history(user_id, session_id, max_messages=8)
    conv_manager.add_user_message(user_id, session_id, message, platform="web")
    response = await agent_executor.execute(message, conversation_history=history)
    conv_manager.add_assistant_message(
        user_id=user_id,
        session_id=session_id,
        content=response.answer,
        tool_calls=response.tool_calls,
        citations=response.citations,
        token_usage=response.total_tokens,
        platform="web",
    )

    return {
        "success": True,
        "data": {
            "answer": response.answer,
            "tool_calls": response.tool_calls,
            "citations": response.citations,
            "tokens": response.total_tokens,
        }
    }


@app.get("/api/chat/stream")
async def chat_stream(
    message: str,
    user_id: str = "anonymous",
    session_id: str = "default",
):
    """SSE 流式聊天接口（Web 调试页使用）。"""
    if not agent_executor or not llm_provider:
        raise HTTPException(status_code=500, detail="Agent 未初始化")

    async def event_generator():
        history = conv_manager.get_conversation_history(user_id, session_id, max_messages=8)
        conv_manager.add_user_message(user_id, session_id, message, platform="web")
        response = await agent_executor.execute(message, conversation_history=history)
        conv_manager.add_assistant_message(
            user_id=user_id,
            session_id=session_id,
            content=response.answer,
            tool_calls=response.tool_calls,
            citations=response.citations,
            token_usage=response.total_tokens,
            platform="web",
        )
        for char in response.answer:
            yield f"data: {json.dumps({'delta': char}, ensure_ascii=False)}\n\n"
        yield f"data: {json.dumps({'done': True, 'tool_calls': response.tool_calls, 'citations': response.citations}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ------------------------------
# 文档管理接口
# ------------------------------

@app.post("/api/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    """上传文档"""
    if not vector_store:
        raise HTTPException(status_code=500, detail="向量存储未初始化")

    # 检查文件类型
    parser = get_parser(file.filename)
    if not parser:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型: {file.filename}"
        )

    # 保存临时文件
    temp_dir = Path(__file__).parent.parent / "data" / "uploads"
    temp_dir.mkdir(parents=True, exist_ok=True)

    safe_filename = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", Path(file.filename or "upload.txt").name)
    temp_path = temp_dir / safe_filename

    try:
        with open(temp_path, "wb") as f:
            content = await file.read()
            f.write(content)

        # 解析文档
        parsed = parser.parse(str(temp_path))

        # 检查是否已存在（增量更新）
        if vector_store.document_exists(parsed.file_hash):
            # 删除旧版本
            vector_store.delete_document(parsed.file_hash)

        # 添加到向量库
        count = await vector_store.add_document(parsed)

        return {
            "success": True,
            "data": {
                "doc_id": parsed.file_hash,
                "filename": parsed.filename,
                "chunks": count,
                "file_size": parsed.file_size,
            }
        }

    finally:
        # 清理临时文件
        if temp_path.exists():
            temp_path.unlink()


@app.get("/api/documents")
async def list_documents():
    """列出所有文档"""
    if not vector_store:
        raise HTTPException(status_code=500, detail="向量存储未初始化")

    docs = vector_store.list_documents()

    return {
        "success": True,
        "data": {
            "documents": docs,
            "total": len(docs),
        }
    }


@app.delete("/api/documents/{doc_id}")
async def delete_document(doc_id: str):
    """删除文档"""
    if not vector_store:
        raise HTTPException(status_code=500, detail="向量存储未初始化")

    count = vector_store.delete_document(doc_id)

    return {
        "success": True,
        "data": {
            "deleted_chunks": count,
        }
    }


@app.get("/api/conversations")
async def list_conversations(user_id: str | None = None):
    """列出真实对话日志。"""
    return {
        "success": True,
        "data": {
            "conversations": conv_manager.list_conversations(user_id=user_id)
        }
    }


@app.get("/api/conversations/{conversation_id}/messages")
async def list_messages(conversation_id: str):
    """列出指定会话的消息。"""
    return {
        "success": True,
        "data": {
            "messages": conv_manager.get_messages(conversation_id)
        }
    }
