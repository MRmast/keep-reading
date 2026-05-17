"""Task Handler - 任务管理（薄适配层）"""
from core.request import Request, Response


def make_handlers(task_service):
    async def list_tasks(request: Request) -> Response:
        query = request.query_params
        tasks = task_service.list_tasks(
            status=query.get("status"),
            limit=int(query.get("limit", 50)),
            offset=int(query.get("offset", 0)),
        )
        return Response.json({"items": tasks})

    async def get_task(request: Request) -> Response:
        task_id = request.path_params.get("id", "")
        task = task_service.get_task(task_id)
        if not task:
            return Response.not_found("Task not found")
        return Response.json(task)

    async def create_task(request: Request) -> Response:
        data = request.json()
        task = task_service.create_task(data.get("type", ""), data.get("payload", {}))
        return Response.json(task, status=201)

    async def delete_task(request: Request) -> Response:
        task_id = request.path_params.get("id", "")
        task_service.delete_task(task_id)
        return Response.json({"success": True})

    return {
        "list_tasks": list_tasks,
        "get_task": get_task,
        "create_task": create_task,
        "delete_task": delete_task,
    }
