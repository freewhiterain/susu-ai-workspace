"""
时间工具
不需要调用 API，直接获取当前时间
"""
from datetime import datetime
from typing import Dict, Any
from .base import BaseTool, ToolResult


class CurrentTimeTool(BaseTool):
    """获取当前时间工具"""

    @property
    def name(self) -> str:
        return "get_current_time"

    @property
    def description(self) -> str:
        return "获取当前的日期和时间。当用户问'现在几点'、'今天几号'等问题时使用。"

    @property
    def parameters(self) -> Dict[str, Dict[str, Any]]:
        return {}  # 不需要参数

    async def execute(self, **kwargs) -> ToolResult:
        """获取当前时间"""
        now = datetime.now()
        return ToolResult(
            success=True,
            data={
                "datetime": now.strftime("%Y-%m-%d %H:%M:%S"),
                "date": now.strftime("%Y-%m-%d"),
                "time": now.strftime("%H:%M:%S"),
                "weekday": now.strftime("%A"),
                "weekday_cn": ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][now.weekday()],
            },
            tool_name=self.name,
        )
