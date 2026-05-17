"""Event 中间件"""
from agent_framework.middleware.base import AgentMiddleware, ExecutionContext, ExecutionResult
from bus.bus import AgentBus
from bus.events import AgentEvents


class EventMiddleware(AgentMiddleware):
    """事件中间件：自动发布事件到 Agent Bus"""

    def __init__(self, bus: AgentBus):
        self.bus = bus

    async def before_execute(self, context: ExecutionContext) -> None:
        await self.bus.publish(AgentEvents(
            type=AgentEvents.STARTED,
            source=context.agent_id,
            data={"task": context.task, "params": context.params},
        ))

    async def after_execute(self, context: ExecutionContext, result: ExecutionResult) -> None:
        await self.bus.publish(AgentEvents(
            type=AgentEvents.COMPLETED if result.success else AgentEvents.ERROR,
            source=context.agent_id,
            data={"task": context.task, "result": result.data},
        ))

    async def on_error(self, context: ExecutionContext, error: Exception) -> None:
        await self.bus.publish(AgentEvents(
            type=AgentEvents.ERROR,
            source=context.agent_id,
            data={"task": context.task, "error": str(error)},
        ))
