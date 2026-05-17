"""Metrics 中间件"""
import time

from agent_framework.middleware.base import AgentMiddleware, ExecutionContext, ExecutionResult


class MetricsMiddleware(AgentMiddleware):
    """指标中间件：收集 Agent 执行指标"""

    def __init__(self):
        self._metrics: dict = {}

    async def before_execute(self, context: ExecutionContext) -> None:
        context.metadata["metrics_start"] = time.time()

    async def after_execute(self, context: ExecutionContext, result: ExecutionResult) -> None:
        start = context.metadata.get("metrics_start", 0)
        duration = time.time() - start

        key = f"{context.agent_type}.{context.task}"
        if key not in self._metrics:
            self._metrics[key] = {"count": 0, "total_time": 0, "errors": 0}

        self._metrics[key]["count"] += 1
        self._metrics[key]["total_time"] += duration
        if not result.success:
            self._metrics[key]["errors"] += 1

    async def on_error(self, context: ExecutionContext, error: Exception) -> None:
        pass

    def get_metrics(self) -> dict:
        return self._metrics
