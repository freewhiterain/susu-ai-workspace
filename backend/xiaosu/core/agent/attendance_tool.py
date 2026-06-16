"""
考勤查询工具
调用内部 Mock API
"""
import httpx
import json
from pathlib import Path
from typing import Dict, Any, Optional
from .base import BaseTool, ToolResult


class AttendanceTool(BaseTool):
    """考勤查询工具"""

    def __init__(self, api_base_url: str = "http://localhost:8000/api/internal"):
        self.api_base_url = api_base_url.rstrip("/")

    @property
    def name(self) -> str:
        return "get_attendance"

    @property
    def description(self) -> str:
        return "查询员工的考勤记录，包括上班时间、下班时间、迟到、早退等情况。需要员工 ID。"

    @property
    def parameters(self) -> Dict[str, Dict[str, Any]]:
        return {
            "emp_id": {
                "type": "string",
                "description": "员工 ID，如 '001', '002'",
                "required": True,
            },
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
        emp_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        **kwargs
    ) -> ToolResult:
        """调用内部 API 查询考勤"""
        try:
            params = {"emp_id": emp_id}
            if start_date:
                params["start_date"] = start_date
            if end_date:
                params["end_date"] = end_date

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.api_base_url}/attendance",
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
                    return self._fallback(emp_id, start_date, end_date)

        except Exception as e:
            fallback = self._fallback(emp_id, start_date, end_date)
            if fallback.success:
                return fallback
            return ToolResult(
                success=False,
                error=f"调用异常: {str(e)}",
                tool_name=self.name,
            )

    def _fallback(
        self,
        emp_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> ToolResult:
        data_path = Path(__file__).resolve().parents[3] / "data" / "attendance.json"
        try:
            records = json.loads(data_path.read_text(encoding="utf-8"))
            records = [item for item in records if item.get("emp_id") == emp_id]
            if start_date:
                records = [item for item in records if item.get("date", "") >= start_date]
            if end_date:
                records = [item for item in records if item.get("date", "") <= end_date]
            return ToolResult(success=True, data=records, tool_name=self.name)
        except Exception as exc:
            return ToolResult(success=False, error=f"本地考勤数据读取失败: {exc}", tool_name=self.name)
