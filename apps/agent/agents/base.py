"""Agent 基类"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from agent_framework.kernel import AgentKernel
from harness.state_machine import AgentState, AgentStateMachine


@dataclass
class AgentConfig:
    name: str = ""
    description: str = ""
    system_prompt: str = ""
    capabilities: list[str] = None
    max_iterations: int = 10
    temperature: float = 0.3


class BaseAgent(ABC):
    """Agent 基类"""

    AGENT_TYPE: str = ""
    DEFAULT_CAPABILITIES: list[str] = []

    def __init__(self, config: AgentConfig, kernel: AgentKernel):
        self.config = config
        self.kernel = kernel
        self.state_machine = AgentStateMachine()

    @abstractmethod
    async def run(self, **params) -> Any:
        """执行 Agent 任务"""
        pass

    def get_capabilities(self) -> list[str]:
        return self.config.capabilities or self.DEFAULT_CAPABILITIES
