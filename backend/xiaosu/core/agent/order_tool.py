"""
订单查询工具
调用内部 Mock API
"""
import httpx
import json
from pathlib import Path
from typing import Dict, Any, Optional
from .base import BaseTool, ToolResult


class OrderTool(BaseTool):
    """订单查询工具"""

    def __init__(self, api_base_url: str = "http://localhost:8000/api/internal"):
        self.api_base_url = api_base_url.rstrip("/")

    @property
    def name(self) -> str:
        return "get_orders"

    @property
    def description(self) -> str:
        return "查询公司订单数据，包括订单金额、客户信息、订单日期等。可以按日期范围查询。"

    @property
    def parameters(self) -> Dict[str, Dict[str, Any]]:
        return {
            "start_date": {
                "type": "string",
                "description": "开始日期，格式 YYYY-MM-DD",
                "required": False,
            },
            "end_date": {
                "type": "string",
                "description": "结束日期，格式 YYYY-MM-DD",
                "required": False,
            }
        }

    async def execute(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        **kwargs
    ) -> ToolResult:
        """调用内部 API 查询订单"""
        try:
            params = {}
            if start_date:
                params["start_date"] = start_date
            if end_date:
                params["end_date"] = end_date

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.api_base_url}/orders",
                    params=params,
                )

                if response.status_code == 200:
                    data = response.json()
                    if data.get("success"):
                        return ToolResult(
                            success=True,
                            data=data.get("data"),
                            tool_name=self.name,
                        )
                    else:
                        return ToolResult(
                            success=False,
                            error=data.get("message", "查询失败"),
                            tool_name=self.name,
                        )
                else:
                    return self._fallback(start_date, end_date)

        except Exception as e:
            fallback = self._fallback(start_date, end_date)
            if fallback.success:
                return fallback
            return ToolResult(
                success=False,
                error=f"调用异常: {str(e)}",
                tool_name=self.name,
            )

    def _fallback(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> ToolResult:
        data_path = Path(__file__).resolve().parents[3] / "data" / "orders.json"
        try:
            orders = json.loads(data_path.read_text(encoding="utf-8"))
            if start_date:
                orders = [item for item in orders if item.get("date", "") >= start_date]
            if end_date:
                orders = [item for item in orders if item.get("date", "") <= end_date]
            return ToolResult(
                success=True,
                data={
                    "orders": orders,
                    "total_count": len(orders),
                    "total_amount": sum(item.get("amount", 0) for item in orders),
                },
                tool_name=self.name,
            )
        except Exception as exc:
            return ToolResult(success=False, error=f"本地订单数据读取失败: {exc}", tool_name=self.name)
