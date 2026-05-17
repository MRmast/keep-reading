"""Agent Bus - 事件总线"""
import asyncio
from typing import Callable

from application.ports.infrastructure import IEventBus, ILogger
from bus.events import AgentEvent
from infrastructure.logging import get_logger


class AgentBus(IEventBus):
    """
    Agent Bus：事件总线

    职责：
    1. 发布/订阅事件
    2. 事件路由
    3. 异步事件处理
    """

    def __init__(self, logger: ILogger = None):
        self._subscribers: dict[str, list[Callable]] = {}
        self._event_queue: asyncio.Queue = asyncio.Queue()
        self._running = False
        self._worker_task: asyncio.Task | None = None
        self._logger = logger or get_logger(__name__)

    def subscribe(self, event_type: str, handler: Callable) -> None:
        """订阅事件"""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(handler)
        self._logger.info("[Bus] Subscribed to %s", event_type)

    def unsubscribe(self, event_type: str, handler: Callable) -> None:
        """取消订阅"""
        if event_type in self._subscribers:
            self._subscribers[event_type] = [h for h in self._subscribers[event_type] if h != handler]

    async def publish(self, event: AgentEvent | dict) -> None:
        """发布事件"""
        if isinstance(event, dict):
            event = AgentEvent(**event)
        await self._event_queue.put(event)

    async def start(self) -> None:
        """启动事件总线"""
        self._running = True
        self._worker_task = asyncio.create_task(self._worker_loop())
        self._logger.info("[Bus] Event bus started")

    async def stop(self) -> None:
        """停止事件总线"""
        self._running = False
        if self._worker_task:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass

    async def _worker_loop(self) -> None:
        """事件处理主循环"""
        while self._running:
            try:
                event = await asyncio.wait_for(self._event_queue.get(), timeout=1.0)
                await self._dispatch(event)
                self._event_queue.task_done()
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break

    async def _dispatch(self, event: AgentEvent) -> None:
        """分发事件到订阅者"""
        handlers = self._subscribers.get(event.type, [])
        if not handlers:
            return

        tasks = [self._safe_call(handler, event) for handler in handlers]
        await asyncio.gather(*tasks, return_exceptions=True)

    async def _safe_call(self, handler: Callable, event: AgentEvent) -> None:
        """安全调用处理器"""
        try:
            if asyncio.iscoroutinefunction(handler):
                await handler(event)
            else:
                handler(event)
        except Exception as e:
            self._logger.error("[Bus] Handler error for %s: %s", event.type, e)
