"""Paper Handler - 论文管理（薄适配层）"""
from core.request import Request, Response
from domain.exceptions import EntityNotFoundError


def make_handlers(paper_service, agent_service):
    async def list_papers(request: Request) -> Response:
        query = request.query_params
        try:
            result = paper_service.list_papers(
                page=int(query.get("page", 1)),
                page_size=int(query.get("pageSize", 20)),
                source=query.get("source"),
                status=query.get("status"),
                search=query.get("search"),
            )
            return Response.json(result)
        except Exception as e:
            return Response.error(str(e), 500)

    async def get_paper(request: Request) -> Response:
        paper_id = request.path_params.get("id", "")
        try:
            paper = paper_service.get_paper(paper_id)
            if not paper:
                return Response.not_found("Paper not found")
            return Response.json(paper)
        except Exception as e:
            return Response.error(str(e), 500)

    async def create_paper(request: Request) -> Response:
        try:
            paper = paper_service.create_paper(request.json())
            return Response.json(paper.to_dict() if hasattr(paper, "to_dict") else paper, status=201)
        except Exception as e:
            return Response.error(str(e), 500)

    async def delete_paper(request: Request) -> Response:
        paper_id = request.path_params.get("id", "")
        try:
            success = paper_service.delete_paper(paper_id)
            if not success:
                return Response.not_found("Paper not found")
            return Response.json({"success": True})
        except Exception as e:
            return Response.error(str(e), 500)

    async def analyze_paper(request: Request) -> Response:
        paper_id = request.path_params.get("id", "")
        data = request.json()
        try:
            agent_id = await agent_service.run_agent_async(
                "analyzer",
                {"paper_id": paper_id, "text": data.get("text", "")},
                event_type="paper.analyzed",
                event_data={"paper_id": paper_id},
            )
            return Response.json({"message": "Analysis started", "agent_id": agent_id})
        except Exception as e:
            return Response.error(str(e), 500)

    async def translate_paper(request: Request) -> Response:
        paper_id = request.path_params.get("id", "")
        data = request.json()
        try:
            agent_id = await agent_service.run_agent_async(
                "translator",
                {"paper_id": paper_id, "sections": data.get("sections")},
                event_type="paper.translated",
                event_data={"paper_id": paper_id},
            )
            return Response.json({"message": "Translation started", "agent_id": agent_id})
        except Exception as e:
            return Response.error(str(e), 500)

    return {
        "list_papers": list_papers,
        "get_paper": get_paper,
        "create_paper": create_paper,
        "delete_paper": delete_paper,
        "analyze_paper": analyze_paper,
        "translate_paper": translate_paper,
    }
