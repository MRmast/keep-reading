"""Note Handler - 笔记管理（薄适配层）"""
from core.request import Request, Response


def make_handlers(note_service):
    async def list_notes(request: Request) -> Response:
        paper_id = request.query_params.get("paperId", "")
        if not paper_id:
            return Response.bad_request("paperId is required")
        return Response.json({"items": note_service.list_notes(paper_id)})

    async def create_note(request: Request) -> Response:
        data = request.json()
        note = note_service.create_note(data)
        return Response.json(note, status=201)

    async def delete_note(request: Request) -> Response:
        note_id = request.path_params.get("id", "")
        note_service.delete_note(note_id)
        return Response.json({"success": True})

    return {
        "list_notes": list_notes,
        "create_note": create_note,
        "delete_note": delete_note,
    }
