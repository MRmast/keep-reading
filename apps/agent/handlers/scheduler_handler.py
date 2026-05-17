"""Scheduler Handler - 定时任务（薄适配层）"""
from core.request import Request, Response


def make_handlers(scheduler_service):
    async def list_scheduled_tasks(request: Request) -> Response:
        return Response.json({"items": scheduler_service.list_tasks()})

    async def get_scheduled_task(request: Request) -> Response:
        task_id = request.path_params.get("id", "")
        task = scheduler_service.get_task(task_id)
        if not task:
            return Response.not_found("Task not found")
        return Response.json(task)

    async def create_scheduled_task(request: Request) -> Response:
        data = request.json()
        try:
            task_id = scheduler_service.create_task(data)
            return Response.json({"id": task_id}, status=201)
        except Exception as e:
            return Response.error(str(e), 500)

    async def delete_scheduled_task(request: Request) -> Response:
        task_id = request.path_params.get("id", "")
        success = scheduler_service.delete_task(task_id)
        return Response.json({"success": success})

    async def pause_scheduled_task(request: Request) -> Response:
        task_id = request.path_params.get("id", "")
        success = scheduler_service.pause_task(task_id)
        return Response.json({"success": success})

    async def resume_scheduled_task(request: Request) -> Response:
        task_id = request.path_params.get("id", "")
        success = scheduler_service.resume_task(task_id)
        return Response.json({"success": success})

    async def trigger_scheduled_task(request: Request) -> Response:
        task_id = request.path_params.get("id", "")
        success = await scheduler_service.trigger_task(task_id)
        return Response.json({"success": success})

    async def get_scheduler_stats(request: Request) -> Response:
        return Response.json(scheduler_service.get_stats())

    return {
        "list_scheduled_tasks": list_scheduled_tasks,
        "get_scheduled_task": get_scheduled_task,
        "create_scheduled_task": create_scheduled_task,
        "delete_scheduled_task": delete_scheduled_task,
        "pause_scheduled_task": pause_scheduled_task,
        "resume_scheduled_task": resume_scheduled_task,
        "trigger_scheduled_task": trigger_scheduled_task,
        "get_scheduler_stats": get_scheduler_stats,
    }
