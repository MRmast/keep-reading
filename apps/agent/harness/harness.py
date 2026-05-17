"""Agent Harness - Agent 运行时容器"""
import asyncio
import time
import traceback
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable

from application.ports.infrastructure import IAgentHarness, ILogger
from application.ports.repositories import ITraceRepository
from harness.state_machine import AgentState, AgentStateMachine
from harness.worker_pool import WorkerPool
from infrastructure.logging import get_logger
from models.trace import ExecutionTrace


@dataclass
class AgentInstance:
    """Agent 实例"""
    id: str
    agent_type: str
    config: dict
    state_machine: AgentStateMachine = field(default_factory=AgentStateMachine)
    capabilities: list[str] = field(default_factory=list)
    memory: dict = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    last_heartbeat: float = field(default_factory=time.time)
    metadata: dict = field(default_factory=dict)


class AgentHarness(IAgentHarness):
    """
    Agent Harness：Agent 运行时容器

    职责：
    1. Agent 生命周期管理（spawn / kill / pause / resume）
    2. Worker Pool 管理
    3. 健康检查
    4. 状态持久化
    """

    def __init__(
        self,
        worker_pool: WorkerPool | None = None,
        max_workers: int = 4,
        trace_repository: ITraceRepository | None = None,
        logger: ILogger | None = None,
    ):
        self.worker_pool = worker_pool or WorkerPool(max_workers=max_workers)
        self._trace_repo = trace_repository
        self._logger = logger or get_logger(__name__)
        self._instances: dict[str, AgentInstance] = {}
        self._factory: dict[str, Callable] = {}
        self._health_check_task: asyncio.Task | None = None
        self._running = False

    def register_factory(self, agent_type: str, factory: Callable) -> None:
        """注册 Agent 工厂函数"""
        self._factory[agent_type] = factory
        self._logger.info("[Harness] Registered factory for %s", agent_type)

    async def spawn(self, agent_type: str, config: dict = None) -> AgentInstance:
        """创建 Agent 实例"""
        if agent_type not in self._factory:
            raise ValueError(f"No factory registered for agent type: {agent_type}")

        agent_id = str(uuid.uuid4())
        instance = AgentInstance(
            id=agent_id,
            agent_type=agent_type,
            config=config or {},
        )

        instance.state_machine.transition(AgentState.INITIALIZING, "spawn")
        factory = self._factory[agent_type]
        capabilities = factory(instance)
        instance.capabilities = capabilities

        self._instances[agent_id] = instance
        instance.state_machine.transition(AgentState.RUNNING, "initialized")

        self._logger.info("[Harness] Spawned %s agent: %s", agent_type, agent_id)
        return instance

    async def kill(self, agent_id: str) -> bool:
        """销毁 Agent 实例"""
        instance = self._instances.get(agent_id)
        if not instance:
            return False

        await self.worker_pool.cancel(agent_id)
        await self._save_state(instance)
        instance.state_machine.transition(AgentState.DESTROYED, "kill")

        del self._instances[agent_id]
        self._logger.info("[Harness] Killed agent: %s", agent_id)
        return True

    async def pause(self, agent_id: str) -> bool:
        """暂停 Agent"""
        instance = self._instances.get(agent_id)
        if not instance:
            return False

        await self.worker_pool.cancel(agent_id)
        instance.state_machine.transition(AgentState.PAUSED, "pause")
        await self._save_state(instance)
        self._logger.info("[Harness] Paused agent: %s", agent_id)
        return True

    async def resume(self, agent_id: str) -> bool:
        """恢复 Agent"""
        instance = self._instances.get(agent_id)
        if not instance:
            return False

        instance.state_machine.transition(AgentState.RUNNING, "resume")
        self._logger.info("[Harness] Resumed agent: %s", agent_id)
        return True

    async def execute(self, agent_id: str, coro: Callable, *args, **kwargs) -> Any:
        """在 Agent 上下文中执行协程"""
        instance = self._instances.get(agent_id)
        if not instance:
            raise ValueError(f"Agent not found: {agent_id}")

        instance.last_heartbeat = time.time()
        trace_id = str(uuid.uuid4())
        start_time = time.time()
        task_name = kwargs.get("_task_name", coro.__name__ if hasattr(coro, "__name__") else str(coro))

        try:
            result = await self.worker_pool.submit(agent_id, coro, *args, **kwargs)
            instance.state_machine.transition(AgentState.COMPLETED, "execute_complete")
            self._record_trace(trace_id, agent_id, instance, task_name, start_time, "success", result=result)
            return result
        except Exception as e:
            instance.state_machine.transition(AgentState.FAILED, f"execute_error: {e}")
            self._record_trace(
                trace_id, agent_id, instance, task_name, start_time, "failed",
                error_type=type(e).__name__, error_message=str(e),
                stack_trace=traceback.format_exc(),
            )
            raise

    def _record_trace(
        self,
        trace_id: str,
        agent_id: str,
        instance: AgentInstance,
        task_name: str,
        start_time: float,
        status: str,
        result: Any = None,
        error_type: str = "",
        error_message: str = "",
        stack_trace: str = "",
    ) -> None:
        if not self._trace_repo:
            return
        try:
            self._trace_repo.create(ExecutionTrace(
                trace_id=trace_id,
                agent_id=agent_id,
                agent_type=instance.agent_type,
                task=task_name,
                status=status,
                error_type=error_type,
                error_message=error_message,
                stack_trace=stack_trace,
                start_time=start_time,
                end_time=time.time(),
                result={"data": str(result)[:500]} if result else {},
            ))
        except Exception:
            pass

    def get_instance(self, agent_id: str) -> AgentInstance | None:
        """获取 Agent 实例"""
        return self._instances.get(agent_id)

    def list_instances(self, agent_type: str = None) -> list[AgentInstance]:
        """列出所有 Agent 实例"""
        instances = list(self._instances.values())
        if agent_type:
            instances = [i for i in instances if i.agent_type == agent_type]
        return instances

    def get_stats(self) -> dict:
        """获取 Harness 统计信息"""
        states = {}
        for instance in self._instances.values():
            state = instance.state_machine.state.value
            states[state] = states.get(state, 0) + 1

        return {
            "total_agents": len(self._instances),
            "states": states,
            "worker_pool": self.worker_pool.get_load(),
        }

    async def start_health_check(self, interval: int = 30) -> None:
        """启动健康检查"""
        self._running = True

        async def check():
            while self._running:
                await asyncio.sleep(interval)
                now = time.time()
                dead = []
                for agent_id, instance in self._instances.items():
                    if now - instance.last_heartbeat > 300:
                        dead.append(agent_id)
                for agent_id in dead:
                    self._logger.warning("[Harness] Agent %s timed out, killing...", agent_id)
                    await self.kill(agent_id)

        self._health_check_task = asyncio.create_task(check())

    async def stop_health_check(self) -> None:
        """停止健康检查"""
        self._running = False
        if self._health_check_task:
            self._health_check_task.cancel()
            try:
                await self._health_check_task
            except asyncio.CancelledError:
                pass

    async def _save_state(self, instance: AgentInstance) -> None:
        """持久化 Agent 状态"""
        pass
