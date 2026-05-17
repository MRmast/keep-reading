"""Retry 中间件"""
import asyncio

from agent_framework.middleware.base import AgentMiddleware, ExecutionContext, ExecutionResult
from infrastructure.logging import get_logger

_logger = get_logger(__name__)


class RetryMiddleware(AgentMiddleware):
    """重试中间件：Agent 失败时自动重试"""

    def __init__(self, max_retries: int = 3, delay: float = 1.0):
        self.max_retries = max_retries
        self.delay = delay

    async def before_execute(self, context: ExecutionContext) -> None:
        context.metadata["retry_count"] = 0

    async def after_execute(self, context: ExecutionContext, result: ExecutionResult) -> None:
        pass

    async def on_error(self, context: ExecutionContext, error: Exception) -> None:
        retry_count = context.metadata.get("retry_count", 0)
        if retry_count < self.max_retries:
            context.metadata["retry_count"] = retry_count + 1
            _logger.warning("[Retry] Retrying %s, attempt %d/%d", context.agent_id, retry_count + 1, self.max_retries)
            await asyncio.sleep(self.delay * (retry_count + 1))
        else:
            _logger.error("[Retry] Max retries exceeded for %s", context.agent_id)
