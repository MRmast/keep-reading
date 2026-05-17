"""Trace Service - 执行轨迹业务逻辑"""
from application.ports.repositories import ITraceRepository


class TraceService:
    """轨迹服务"""

    def __init__(self, trace_repository: ITraceRepository):
        self._repo = trace_repository

    def list_traces(self, limit: int = 50, agent_type: str = "", status: str = "") -> list[dict]:
        if status == "failed":
            traces = self._repo.list_failed(limit=limit)
        elif agent_type:
            traces = self._repo.list_by_type(agent_type, limit=limit)
        else:
            traces = self._repo.list_recent(limit=limit)

        return [
            {
                "id": t.trace_id,
                "agentId": t.agent_id,
                "agentType": t.agent_type,
                "task": t.task,
                "status": t.status,
                "errorType": t.error_type,
                "errorMessage": t.error_message,
                "startTime": t.start_time,
                "endTime": t.end_time,
                "duration": round(t.end_time - t.start_time, 3) if t.end_time > t.start_time else 0,
                "params": t.params,
                "result": t.result,
            }
            for t in traces
        ]

    def get_trace(self, trace_id: str) -> dict | None:
        trace = self._repo.get(trace_id)
        if not trace:
            return None
        return {
            "id": trace.trace_id,
            "agentId": trace.agent_id,
            "agentType": trace.agent_type,
            "task": trace.task,
            "status": trace.status,
            "errorType": trace.error_type,
            "errorMessage": trace.error_message,
            "stackTrace": trace.stack_trace,
            "startTime": trace.start_time,
            "endTime": trace.end_time,
            "params": trace.params,
            "result": trace.result,
            "metadata": trace.metadata,
        }
