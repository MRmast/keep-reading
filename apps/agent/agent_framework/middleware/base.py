"""Agent 中间件基类"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ExecutionContext:
    """Agent 执行上下文"""
    agent_id: str = ""
    agent_type: str = ""
    task: str = ""
    params: dict = field(default_factory=dict)
    capabilities: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


@dataclass
class ExecutionResult:
    """Agent 执行结果"""
    success: bool = False
    data: Any = None
    error: str = ""
    execution_time: float = 0.0


class AgentMiddleware(ABC):
    """Agent 中间件基类"""

    @abstractmethod
    async def before_execute(self, context: ExecutionContext) -> None:
        """Agent 执行前调用"""
        pass

    @abstractmethod
    async def after_execute(self, context: ExecutionContext, result: ExecutionResult) -> None:
        """Agent 执行后调用"""
        pass

    @abstractmethod
    async def on_error(self, context: ExecutionContext, error: Exception) -> None:
        """Agent 执行出错时调用"""
        pass
