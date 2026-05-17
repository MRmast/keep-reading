"""Scheduler Service - 定时任务业务逻辑"""
from application.ports.infrastructure import IScheduler
from core.scheduler import ScheduleType, ScheduledTask


class SchedulerService:
    """调度器服务"""

    def __init__(self, scheduler: IScheduler):
        self._scheduler = scheduler

    def list_tasks(self) -> list[dict]:
        return [self._task_to_dict(t) for t in self._scheduler.list_tasks()]

    def get_task(self, task_id: str) -> dict | None:
        task = self._scheduler.get_task(task_id)
        return self._task_to_dict(task) if task else None

    def create_task(self, data: dict) -> str:
        import time
        task = ScheduledTask(
            id=data.get("id", ""),
            name=data.get("name", ""),
            task_type=data.get("taskType", ""),
            schedule_type=ScheduleType(data.get("scheduleType", "interval")),
            schedule_config=data.get("scheduleConfig", {}),
            payload=data.get("payload", {}),
            enabled=data.get("enabled", True),
            max_retries=data.get("maxRetries", 3),
            timeout=data.get("timeout", 300),
        )
        if not task.id:
            import uuid
            task.id = str(uuid.uuid4())
        task.created_at = time.time()
        return self._scheduler.add_task(task)

    def delete_task(self, task_id: str) -> bool:
        return self._scheduler.delete_task(task_id)

    def pause_task(self, task_id: str) -> bool:
        return self._scheduler.pause_task(task_id)

    def resume_task(self, task_id: str) -> bool:
        return self._scheduler.resume_task(task_id)

    async def trigger_task(self, task_id: str) -> bool:
        return await self._scheduler.trigger_now(task_id)

    def get_stats(self) -> dict:
        return self._scheduler.get_stats()

    @staticmethod
    def _task_to_dict(task) -> dict:
        return {
            "id": task.id,
            "name": task.name,
            "taskType": task.task_type,
            "scheduleType": task.schedule_type.value,
            "scheduleConfig": task.schedule_config,
            "payload": task.payload,
            "enabled": task.enabled,
            "runCount": task.run_count,
            "errorCount": task.error_count,
            "lastRun": task.last_run,
            "nextRun": task.next_run,
            "maxRetries": task.max_retries,
            "timeout": task.timeout,
        }
