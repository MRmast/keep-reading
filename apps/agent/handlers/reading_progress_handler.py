"""Reading Progress Handler - 阅读进度（薄适配层）"""
from core.request import Request, Response


def make_handlers(reading_progress_service):
    async def get_progress(request: Request) -> Response:
        paper_id = request.query_params.get("paperId", "")
        user_id = request.query_params.get("userId", "")
        if not paper_id:
            return Response.bad_request("paperId is required")
        progress = reading_progress_service.get_progress(paper_id, user_id)
        return Response.json(progress or {"paperId": paper_id, "currentPage": 0, "percentage": 0})

    async def save_progress(request: Request) -> Response:
        data = request.json()
        progress = reading_progress_service.save_progress(data)
        return Response.json(progress)

    async def list_progress(request: Request) -> Response:
        user_id = request.query_params.get("userId", "")
        limit = int(request.query_params.get("limit", 50))
        return Response.json({"items": reading_progress_service.list_by_user(user_id, limit)})

    return {
        "get_progress": get_progress,
        "save_progress": save_progress,
        "list_progress": list_progress,
    }
