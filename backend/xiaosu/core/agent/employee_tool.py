"""
员工信息查询工具
调用内部 Mock API
"""
import httpx
import json
from pathlib import Path
from typing import Dict, Any
from .base import BaseTool, ToolResult


class EmployeeInfoTool(BaseTool):
    """员工信息查询工具"""

    def __init__(self, api_base_url: str = "http://localhost:8000/api/internal"):
        self.api_base_url = api_base_url.rstrip("/")

    @property
    def name(self) -> str:
        return "get_employee_info"

    @property
    def description(self) -> str:
        return "查询员工的基本信息，包括部门、职位、入职时间等。需要员工 ID 或姓名作为参数。"

    @property
    def parameters(self) -> Dict[str, Dict[str, Any]]:
        return {
            "emp_id": {
                "type": "string",
                "description": "员工 ID，如 '001', '002'",
                "required": True,
            }
        }

    async def execute(self, emp_id: str, **kwargs) -> ToolResult:
        """调用内部 API 查询员工信息"""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.api_base_url}/employee/{emp_id}"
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
                    return self._fallback(emp_id)

        except Exception as e:
            fallback = self._fallback(emp_id)
            if fallback.success:
                return fallback
            return ToolResult(
                success=False,
                error=f"调用异常: {str(e)}",
                tool_name=self.name,
            )

    def _fallback(self, emp_id: str) -> ToolResult:
        """Fallback for tests/demo when the HTTP service is not running."""
        data_path = Path(__file__).resolve().parents[3] / "data" / "employees.json"
        try:
            employees = json.loads(data_path.read_text(encoding="utf-8"))
            for employee in employees:
                if employee.get("id") == emp_id:
                    return ToolResult(success=True, data=employee, tool_name=self.name)
        except Exception:
            pass
        return ToolResult(success=False, error=f"未找到员工 ID: {emp_id}", tool_name=self.name)
