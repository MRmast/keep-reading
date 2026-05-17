"""Agent 工具系统"""
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from infrastructure.logging import get_logger

_logger = get_logger(__name__)


@dataclass
class ToolParameter:
    name: str
    type: str
    description: str
    required: bool = True
    default: Any = None
    enum: list[Any] = field(default_factory=list)


@dataclass
class ToolResult:
    success: bool
    data: Any = None
    error: str = ""

    def to_string(self) -> str:
        if self.success:
            return self.data if isinstance(self.data, str) else json.dumps(self.data, ensure_ascii=False, default=str)
        return f"Error: {self.error}"


class Tool(ABC):
    name: str = ""
    description: str = ""
    parameters: list[ToolParameter] = field(default_factory=list)

    @abstractmethod
    async def execute(self, **params) -> ToolResult:
        pass

    def to_schema(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": {
                "type": "object",
                "properties": {
                    p.name: {"type": p.type, "description": p.description, **({"enum": p.enum} if p.enum else {})}
                    for p in self.parameters
                },
                "required": [p.name for p in self.parameters if p.required],
            },
        }


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool
        _logger.info("[ToolRegistry] Registered: %s", tool.name)

    def get(self, name: str) -> Tool:
        if name not in self._tools:
            raise ValueError(f"Tool not found: {name}")
        return self._tools[name]

    def list_tools(self) -> list[dict]:
        return [tool.to_schema() for tool in self._tools.values()]

    def has(self, name: str) -> bool:
        return name in self._tools


class ToolExecutor:
    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    async def execute(self, tool_name: str, params: dict) -> ToolResult:
        try:
            tool = self.registry.get(tool_name)
            return await tool.execute(**params)
        except Exception as e:
            return ToolResult(success=False, error=str(e))
