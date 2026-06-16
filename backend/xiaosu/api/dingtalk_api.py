"""
钉钉 Webhook API
接收钉钉消息回调，调用 Agent 处理后回复
"""
import os
from fastapi import APIRouter, Request, HTTPException, Header, BackgroundTasks

from xiaosu.im.dingtalk import DingTalkBot
from xiaosu.core.llm import get_llm_provider
from xiaosu.core.agent import AgentExecutor, EmployeeInfoTool, AttendanceTool, OrderTool, CurrentTimeTool
from xiaosu.core.memory import conv_manager

router = APIRouter(prefix="/api/dingtalk", tags=["钉钉"])

# 初始化钉钉机器人
dingtalk_bot = DingTalkBot(
    app_key=os.getenv("DINGTALK_APP_KEY", ""),
    app_secret=os.getenv("DINGTALK_APP_SECRET", ""),
    webhook_secret=os.getenv("DINGTALK_WEBHOOK_SECRET", ""),
)

# 初始化 Agent
llm_provider = get_llm_provider(
    provider_type=os.getenv("LLM_PROVIDER", "mock"),
)

tools = [
    EmployeeInfoTool(),
    AttendanceTool(),
    OrderTool(),
    CurrentTimeTool(),
]

agent_executor = AgentExecutor(
    llm_provider=llm_provider,
    tools=tools,
    rag_retriever=None,
)


@router.post("/webhook")
async def dingtalk_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    timestamp: str = Header(None),
    sign: str = Header(None, alias="sign"),
):
    """钉钉消息回调接口"""
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="无效的 JSON")

    # 验证 URL 回调（钉钉第一次配置时的校验）
    if payload.get("type") == "url_verification":
        return {"challenge": payload.get("challenge", "")}

    # 验证签名
    if dingtalk_bot.webhook_secret and timestamp and sign:
        body = await request.body()
        if not dingtalk_bot.verify_signature(timestamp, sign, body):
            raise HTTPException(status_code=403, detail="签名验证失败")

    # 解析消息
    msg = dingtalk_bot.parse_message(payload)

    # 群聊时只处理 @机器人 的消息
    if msg["is_group"] and not msg["is_robot_mentioned"]:
        return {"success": True, "message": "无需响应"}

    user_id = msg["user_id"]
    content = msg["content"]
    conversation_type = msg["conversation_type"]

    if not content or not user_id:
        return {"success": True, "message": "空消息"}

    background_tasks.add_task(process_dingtalk_message, msg)

    return {
        "success": True,
        "message": "accepted",
    }


async def process_dingtalk_message(msg: dict) -> None:
    """Process DingTalk messages after the webhook has ACKed."""
    conv_manager.add_user_message(
        user_id=msg["user_id"],
        session_id=msg["session_id"],
        content=msg["content"],
        platform="dingtalk",
    )

    history = conv_manager.get_conversation_history(
        user_id=msg["user_id"],
        session_id=msg["session_id"],
        max_messages=6,
    )

    response = await agent_executor.execute(
        user_query=msg["content"],
        conversation_history=history,
    )

    formatted_answer = dingtalk_bot.format_citations_message(
        answer=response.answer,
        citations=response.citations or [],
    )

    await dingtalk_bot.send_text_message(
        user_id=msg["user_id"],
        content=formatted_answer,
        conversation_type=msg["conversation_type"],
    )

    conv_manager.add_assistant_message(
        user_id=msg["user_id"],
        session_id=msg["session_id"],
        content=response.answer,
        tool_calls=response.tool_calls,
        citations=response.citations,
        token_usage=response.total_tokens,
        platform="dingtalk",
    )


@router.get("/test")
async def test_dingtalk():
    """测试钉钉配置"""
    return {
        "app_key_configured": bool(dingtalk_bot.app_key),
        "app_secret_configured": bool(dingtalk_bot.app_secret),
        "webhook_url": "/api/dingtalk/webhook",
        "llm_provider": llm_provider.__class__.__name__,
    }
