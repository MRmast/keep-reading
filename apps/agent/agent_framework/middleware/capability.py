"""Capability 中间件"""
from agent_framework.middleware.base import AgentMiddleware, ExecutionContext, ExecutionResult
from capability.checker import CapabilityChecker


class CapabilityMiddleware(AgentMiddleware):
    """能力检查中间件"""

    def __init__(self, required_capabilities: list[str] = None):
        self.checker = CapabilityChecker()
        self.required = required_capabilities or []

    async def before_execute(self, context: ExecutionContext) -> None:
        for cap in self.required:
            self.checker.require(context.capabilities, cap)

    async def after_execute(self, context: ExecutionContext, result: ExecutionResult) -> None:
        pass

    async def on_error(self, context: ExecutionContext, error: Exception) -> None:
        pass
