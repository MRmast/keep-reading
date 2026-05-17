"""Trace Handler - 执行轨迹（薄适配层）"""
from core.request import Request, Response


def make_handlers(trace_service):
    async def list_traces(request: Request) -> Response:
        limit = int(request.query_params.get("limit", "50"))
        agent_type = request.query_params.get("agentType", "")
        status = request.query_params.get("status", "")
        return Response.json({"items": trace_service.list_traces(limit, agent_type, status)})

    async def get_trace(request: Request) -> Response:
        trace_id = request.path_params.get("id", "")
        if not trace_id:
            return Response.bad_request("trace id is required")
        trace = trace_service.get_trace(trace_id)
        if not trace:
            return Response.not_found("Trace not found")
        return Response.json(trace)

    return {
        "list_traces": list_traces,
        "get_trace": get_trace,
    }
