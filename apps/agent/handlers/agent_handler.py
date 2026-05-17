"""Agent Handler - Agent 管理（薄适配层）"""
from core.request import Request, Response


def make_handlers(agent_service):
    async def list_agents(request: Request) -> Response:
        agent_type = request.query_params.get("type", None)
        return Response.json({"items": agent_service.list_agents(agent_type)})

    async def get_agent(request: Request) -> Response:
        agent_id = request.path_params.get("id", "")
        agent = agent_service.get_agent(agent_id)
        if not agent:
            return Response.not_found("Agent not found")
        return Response.json(agent)

    async def kill_agent(request: Request) -> Response:
        agent_id = request.path_params.get("id", "")
        success = await agent_service.kill_agent(agent_id)
        return Response.json({"success": success})

    async def pause_agent(request: Request) -> Response:
        agent_id = request.path_params.get("id", "")
        success = await agent_service.pause_agent(agent_id)
        return Response.json({"success": success})

    async def resume_agent(request: Request) -> Response:
        agent_id = request.path_params.get("id", "")
        success = await agent_service.resume_agent(agent_id)
        return Response.json({"success": success})

    async def get_harness_stats(request: Request) -> Response:
        return Response.json(agent_service.get_harness_stats())

    return {
        "list_agents": list_agents,
        "get_agent": get_agent,
        "kill_agent": kill_agent,
        "pause_agent": pause_agent,
        "resume_agent": resume_agent,
        "get_harness_stats": get_harness_stats,
    }
