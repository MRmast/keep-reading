"""Audit 中间件"""
import time

from agent_framework.middleware.base import AgentMiddleware, ExecutionContext, ExecutionResult
from infrastructure.logging import get_logger

_logger = get_logger(__name__)


class AuditMiddleware(AgentMiddleware):
    """审计中间件：记录 Agent 操作日志"""

    async def before_execute(self, context: ExecutionContext) -> None:
        context.metadata["audit_start_time"] = time.time()
        _logger.info("[Audit] Agent %s (%s) starting task: %s", context.agent_id, context.agent_type, context.task)

    async def after_execute(self, context: ExecutionContext, result: ExecutionResult) -> None:
        start = context.metadata.get("audit_start_time", 0)
        duration = time.time() - start
        _logger.info("[Audit] Agent %s completed in %.2fs, success=%s", context.agent_id, duration, result.success)

    async def on_error(self, context: ExecutionContext, error: Exception) -> None:
        _logger.error("[Audit] Agent %s failed: %s", context.agent_id, error)
