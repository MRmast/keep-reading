"""Agent Service - Agent 编排业务逻辑"""
import asyncio

from application.ports.infrastructure import IAgentHarness, IEventBus
from domain.exceptions import EntityNotFoundError


class AgentService:
    """Agent 服务：封装 Harness 操作"""

    def __init__(self, harness: IAgentHarness, event_bus: IEventBus | None = None):
        self._harness = harness
        self._bus = event_bus

    async def run_agent_task(self, agent_type: str, params: dict, task_name: str = "") -> dict:
        """创建 Agent，执行任务，销毁 Agent"""
        instance = await self._harness.spawn(agent_type, params)
        agent = instance.metadata.get("agent")
        try:
            if agent:
                result = await self._harness.execute(instance.id, agent.run, **params)
            else:
                result = {"agent_id": instance.id, "status": "spawned"}
            return {"result": result, "agent_id": instance.id}
        finally:
            await self._harness.kill(instance.id)

    async def run_agent_async(self, agent_type: str, params: dict, event_type: str = "", event_data: dict = None) -> str:
        """异步启动 Agent 任务（fire-and-forget）"""
        instance = await self._harness.spawn(agent_type, params)
        agent = instance.metadata.get("agent")

        async def _run():
            try:
                result = await self._harness.execute(instance.id, agent.run, **params)
                await self._harness.kill(instance.id)
                if self._bus and event_type:
                    await self._bus.publish({
                        "type": event_type,
                        "source": instance.id,
                        "data": event_data or {"result": result},
                    })
                return result
            except Exception:
                await self._harness.kill(instance.id)
                raise

        asyncio.create_task(_run())
        return instance.id

    def list_agents(self, agent_type: str | None = None) -> list[dict]:
        instances = self._harness.list_instances(agent_type)
        return [
            {
                "id": i.id,
                "type": i.agent_type,
                "status": i.state_machine.state.value,
                "capabilities": i.capabilities,
                "createdAt": i.created_at,
                "lastHeartbeat": i.last_heartbeat,
            }
            for i in instances
        ]

    def get_agent(self, agent_id: str) -> dict | None:
        instance = self._harness.get_instance(agent_id)
        if not instance:
            return None
        return {
            "id": instance.id,
            "type": instance.agent_type,
            "status": instance.state_machine.state.value,
            "capabilities": instance.capabilities,
            "createdAt": instance.created_at,
            "lastHeartbeat": instance.last_heartbeat,
        }

    async def kill_agent(self, agent_id: str) -> bool:
        return await self._harness.kill(agent_id)

    async def pause_agent(self, agent_id: str) -> bool:
        return await self._harness.pause(agent_id)

    async def resume_agent(self, agent_id: str) -> bool:
        return await self._harness.resume(agent_id)

    def get_harness_stats(self) -> dict:
        return self._harness.get_stats()
