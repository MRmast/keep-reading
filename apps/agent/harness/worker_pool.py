"""Agent Worker Pool"""
import asyncio
from typing import Any, Callable


class WorkerPool:
    """Agent Worker Pool：管理 Agent 的执行线程/协程"""

    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers
        self._semaphore = asyncio.Semaphore(max_workers)
        self._workers: dict[str, asyncio.Task] = {}
        self._running = False

    async def submit(self, agent_id: str, coro: Callable, *args, **kwargs) -> Any:
        """提交任务到 Worker Pool"""
        async with self._semaphore:
            task = asyncio.create_task(coro(*args, **kwargs))
            self._workers[agent_id] = task
            try:
                result = await task
                return result
            finally:
                self._workers.pop(agent_id, None)

    async def cancel(self, agent_id: str) -> bool:
        """取消 Agent 任务"""
        task = self._workers.get(agent_id)
        if task and not task.done():
            task.cancel()
            return True
        return False

    def get_running(self) -> list[str]:
        """获取正在运行的 Agent ID 列表"""
        return [aid for aid, task in self._workers.items() if not task.done()]

    def get_load(self) -> dict:
        """获取 Worker Pool 负载"""
        running = len(self.get_running())
        return {
            "running": running,
            "max_workers": self.max_workers,
            "available": self.max_workers - running,
            "utilization": running / self.max_workers if self.max_workers > 0 else 0,
        }
