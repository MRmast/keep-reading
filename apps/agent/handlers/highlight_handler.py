"""Highlight Handler - 高亮管理（薄适配层）"""
from core.request import Request, Response


def make_handlers(highlight_service):
    async def list_highlights(request: Request) -> Response:
        paper_id = request.query_params.get("paperId", "")
        if not paper_id:
            return Response.bad_request("paperId is required")
        return Response.json({"items": highlight_service.list_highlights(paper_id)})

    async def create_highlight(request: Request) -> Response:
        data = request.json()
        highlight = highlight_service.create_highlight(data)
        return Response.json(highlight, status=201)

    async def delete_highlight(request: Request) -> Response:
        highlight_id = request.path_params.get("id", "")
        highlight_service.delete_highlight(highlight_id)
        return Response.json({"success": True})

    return {
        "list_highlights": list_highlights,
        "create_highlight": create_highlight,
        "delete_highlight": delete_highlight,
    }
