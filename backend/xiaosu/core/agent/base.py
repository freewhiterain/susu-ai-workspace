"""
Agent 工具基类
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List
from dataclasses import dataclass


@dataclass
class ToolResult:
    """工具执行结果"""
    success: bool
    data: Any = None
    error: str = ""
    tool_name: str = ""


class BaseTool(ABC):
    """工具基类"""

    @property
    @abstractmethod
    def name(self) -> str:
        """工具名称"""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """工具描述（给 LLM 看的，帮助它决定是否调用）"""
        pass

    @property
    def parameters(self) -> Dict[str, Dict[str, Any]]:
        """
        参数定义，格式：
        {
            "param_name": {
                "type": "string",
                "description": "参数描述",
                "required": True/False,
            }
        }
        """
        return {}

    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        """执行工具"""
        pass

    def format_for_prompt(self) -> str:
        """将工具信息格式化为 prompt 中的描述"""
        params_desc = []
        for name, info in self.parameters.items():
            required = "【必需】" if info.get("required", False) else "【可选】"
            params_desc.append(f"  - {name} ({info.get('type', 'string')}) {required}: {info.get('description', '')}")

        params_str = "\n".join(params_desc) if params_desc else "  无参数"

        return f"""
【工具名称】{self.name}
【工具描述】{self.description}
【参数列表】
{params_str}
""".strip()
