"""Chat Handler - 论文对话（薄适配层）"""
from core.request import Request, Response
from domain.exceptions import DomainError


def make_handlers(chat_service):
    async def chat_about_paper(request: Request) -> Response:
        data = request.json()
        try:
            result = await chat_service.chat_about_paper(
                paper_id=data.get("paperId", ""),
                user_id=data.get("userId", ""),
                message=data.get("message", ""),
            )
            return Response.json(result)
        except DomainError as e:
            return Response.error(str(e), 400)
        except Exception as e:
            return Response.error(str(e), 500)

    async def get_chat_history(request: Request) -> Response:
        paper_id = request.query_params.get("paperId", "")
        user_id = request.query_params.get("userId", "")
        try:
            items = chat_service.get_chat_history(paper_id, user_id)
            return Response.json({"items": items})
        except Exception as e:
            return Response.error(str(e), 500)

    async def clear_chat_history(request: Request) -> Response:
        chat_service.clear_chat_history()
        return Response.json({"success": True})

    async def set_user_direction(request: Request) -> Response:
        data = request.json()
        direction = data.get("direction", "")
        if not direction:
            return Response.bad_request("direction is required")
        try:
            chat_service.set_user_direction(direction)
            return Response.json({"success": True, "direction": direction})
        except Exception as e:
            return Response.error(str(e), 500)

    async def get_user_direction(request: Request) -> Response:
        try:
            direction = chat_service.get_user_direction()
            return Response.json({"direction": direction})
        except Exception as e:
            return Response.error(str(e), 500)

    return {
        "chat_about_paper": chat_about_paper,
        "get_chat_history": get_chat_history,
        "clear_chat_history": clear_chat_history,
        "set_user_direction": set_user_direction,
        "get_user_direction": get_user_direction,
    }
