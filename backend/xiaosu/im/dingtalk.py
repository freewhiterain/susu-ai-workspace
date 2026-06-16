"""
钉钉机器人集成
支持群聊 @机器人 和私聊消息
"""
import hashlib
import hmac
import base64
import time
import httpx
import json
from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class DingTalkMessage:
    """钉钉消息"""
    msgtype: str  # text / markdown
    content: str
    at_user_ids: list = None
    is_at_all: bool = False


class DingTalkBot:
    """钉钉机器人客户端"""

    def __init__(
        self,
        app_key: str,
        app_secret: str,
        webhook_secret: Optional[str] = None,
    ):
        self.app_key = app_key
        self.app_secret = app_secret
        self.webhook_secret = webhook_secret
        self._access_token = None
        self._token_expire_time = 0

    async def get_access_token(self) -> str:
        """获取企业内部应用 Access Token"""
        if self._access_token and time.time() < self._token_expire_time - 60:
            return self._access_token

        url = "https://oapi.dingtalk.com/gettoken"
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                url,
                params={
                    "appkey": self.app_key,
                    "appsecret": self.app_secret,
                },
            )
            data = resp.json()

        if data.get("errcode") != 0:
            raise Exception(f"获取 Access Token 失败: {data}")

        self._access_token = data["access_token"]
        self._token_expire_time = time.time() + data["expires_in"]
        return self._access_token

    def verify_signature(self, timestamp: str, sign: str, body: bytes) -> bool:
        """验证 Webhook 签名（可选）"""
        if not self.webhook_secret:
            return True

        string_to_sign = f"{timestamp}\n{self.webhook_secret}"
        hmac_code = hmac.new(
            self.webhook_secret.encode("utf-8"),
            string_to_sign.encode("utf-8"),
            digestmod=hashlib.sha256,
        ).digest()
        expected_sign = base64.b64encode(hmac_code).decode("utf-8")

        return sign == expected_sign

    def parse_message(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """解析钉钉 Webhook 消息"""
        msg_type = payload.get("msgtype", "")
        sender_id = payload.get("senderStaffId", "") or payload.get("senderId", "")
        sender_nick = payload.get("senderNick", "")

        # 群聊/私聊判断
        conversation_type = payload.get("conversationType", "1")  # 1=私聊, 2=群聊
        conversation_id = payload.get("conversationId", "")

        # 提取消息内容
        content = ""
        if msg_type == "text":
            content = payload.get("text", {}).get("content", "")
        elif msg_type == "markdown":
            content = payload.get("markdown", {}).get("text", "")

        # 移除 @机器人 的标记
        content = content.replace("@小苏", "").strip()

        # 是否 @ 机器人
        is_robot_mentioned = False
        at_users = payload.get("atUsers", [])
        for user in at_users:
            if user.get("dingtalkId") == "robot":
                is_robot_mentioned = True
                break

        return {
            "user_id": sender_id,
            "user_name": sender_nick,
            "session_id": conversation_id,
            "content": content,
            "msg_type": msg_type,
            "conversation_type": conversation_type,
            "is_group": conversation_type == "2",
            "is_robot_mentioned": is_robot_mentioned,
        }

    async def send_text_message(
        self,
        user_id: str,
        content: str,
        conversation_type: str = "1",
    ) -> bool:
        """
        发送文本消息
        :param user_id: 接收者用户 ID
        :param content: 消息内容
        :param conversation_type: 1=私聊, 2=群聊
        """
        try:
            token = await self.get_access_token()

            # 私聊用发送工作消息接口
            if conversation_type == "1":
                url = "https://api.dingtalk.com/v1.0/robot/oToMessages"
                async with httpx.AsyncClient() as client:
                    resp = await client.post(
                        url,
                        headers={
                            "x-acs-dingtalk-access-token": token,
                            "Content-Type": "application/json",
                        },
                        json={
                            "robotCode": self.app_key,
                            "userIds": [user_id],
                            "msgKey": "sampleText",
                            "msgParam": json.dumps({"content": content}, ensure_ascii=False),
                        },
                    )
                    data = resp.json()
                    return data.get("processQueryKey") is not None

            # 群聊用群消息接口（简化版，实际需要群机器人 webhook）
            else:
                # 群聊消息简化处理
                print(f"[群聊消息] -> {user_id}: {content[:50]}")
                return True

        except Exception as e:
            print(f"发送钉钉消息失败: {e}")
            return False

    async def send_markdown_message(
        self,
        user_id: str,
        title: str,
        content: str,
        conversation_type: str = "1",
    ) -> bool:
        """发送 Markdown 消息（用于显示引用来源）"""
        try:
            token = await self.get_access_token()

            if conversation_type == "1":
                url = "https://api.dingtalk.com/v1.0/robot/oToMessages"
                async with httpx.AsyncClient() as client:
                    resp = await client.post(
                        url,
                        headers={
                            "x-acs-dingtalk-access-token": token,
                            "Content-Type": "application/json",
                        },
                        json={
                            "robotCode": self.app_key,
                            "userIds": [user_id],
                            "msgKey": "sampleMarkdown",
                            "msgParam": json.dumps({
                                "title": title,
                                "text": content,
                            }, ensure_ascii=False),
                        },
                    )
                    data = resp.json()
                    return data.get("processQueryKey") is not None

            return True

        except Exception as e:
            print(f"发送钉钉 Markdown 消息失败: {e}")
            return False

    def format_citations_message(self, answer: str, citations: list) -> str:
        """
        格式化带引用的消息（钉钉 Markdown 格式）
        :param answer: 回答内容
        :param citations: 引用来源列表
        :return: 格式化后的 Markdown
        """
        if not citations:
            return answer

        # 构建引用部分
        citation_text = "\n\n---\n**引用来源：**\n"
        for i, cite in enumerate(citations, 1):
            filename = cite.get("filename", f"文档{i}")
            content = cite.get("content", "")[:100] + "..."
            citation_text += f"{i}. 「{filename}」\n   > {content}\n"

        return answer + citation_text
