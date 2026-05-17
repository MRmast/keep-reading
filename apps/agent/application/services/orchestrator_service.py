"""Workflow Post-Processor - 工作流后处理服务

从 Orchestrator 提取的审核和失败诊断逻辑。
"""
from application.ports.infrastructure import IAgentHarness, ILogger
from application.ports.repositories import ITraceRepository
from infrastructure.logging import get_logger


class WorkflowPostProcessor:
    """工作流步骤后处理器：质量审核 + 失败诊断"""

    def __init__(
        self,
        harness: IAgentHarness,
        trace_repository: ITraceRepository,
        logger: ILogger | None = None,
    ):
        self._harness = harness
        self._trace_repo = trace_repository
        self._logger = logger or get_logger(__name__)

    async def review_step(self, step, result) -> None:
        """触发审核员 Agent 对步骤结果进行质量审核"""
        if step.agent_type not in ("analyzer", "translator", "crawler", "comparer"):
            return
        paper_id = step.params.get("paper_id", "")
        if not paper_id:
            return

        reviewer = None
        try:
            reviewer = await self._harness.spawn("reviewer", {"paper_id": paper_id})
            agent = reviewer.metadata.get("agent")
            if agent:
                review = await self._harness.execute(
                    reviewer.id,
                    agent.run,
                    operation=step.agent_type,
                    paper_id=paper_id,
                    result=result if isinstance(result, dict) else {"result": str(result)},
                )
                step.result = {"original": result, "review": review}
        except Exception as e:
            self._logger.warning("[Orchestrator] Reviewer failed for step %s: %s", step.id, e)
        finally:
            if reviewer:
                await self._harness.kill(reviewer.id)

    async def handle_failure(self, step, error) -> None:
        """处理步骤失败：启动 Failure Handler Agent 进行诊断"""
        handler = None
        try:
            recent_traces = self._trace_repo.list_by_type(step.agent_type, limit=5)

            trace_data = {
                "trace_id": str(__import__("uuid").uuid4()),
                "agent_type": step.agent_type,
                "task": step.name,
                "error_type": type(error).__name__,
                "error_message": str(error),
                "stack_trace": __import__("traceback").format_exc(),
                "history": "\n".join([
                    f"- {t.task}: {t.status} ({t.error_type})" for t in recent_traces
                ]),
            }

            handler = await self._harness.spawn("failure_handler", {})
            agent = handler.metadata.get("agent")
            if agent:
                diagnosis = await self._harness.execute(
                    handler.id,
                    agent.run,
                    trace=trace_data,
                )
                step.result = {"error": str(error), "diagnosis": diagnosis}
                self._logger.info(
                    "[Orchestrator] Failure diagnosis for %s: %s, retry=%s",
                    step.id,
                    diagnosis.get("failure_type", "unknown"),
                    diagnosis.get("retry_recommended", False),
                )
        except Exception as e:
            self._logger.error("[Orchestrator] Failure handler failed for step %s: %s", step.id, e)
        finally:
            if handler:
                await self._harness.kill(handler.id)
