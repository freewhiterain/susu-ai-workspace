"""
Agent 模块
"""
from .base import BaseTool, ToolResult
from .employee_tool import EmployeeInfoTool
from .attendance_tool import AttendanceTool
from .order_tool import OrderTool
from .time_tool import CurrentTimeTool
from .executor import AgentExecutor, AgentResponse

__all__ = [
    "BaseTool",
    "ToolResult",
    "EmployeeInfoTool",
    "AttendanceTool",
    "OrderTool",
    "CurrentTimeTool",
    "AgentExecutor",
    "AgentResponse",
]
