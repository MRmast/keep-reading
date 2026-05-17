"""Task Service"""
from models.task import TaskRecord
from application.ports.repositories import ITaskRepository


class TaskService:
    def __init__(self, repo: ITaskRepository):
        self._repo = repo

    def list_tasks(self, status=None, limit=50, offset=0):
        return [t.to_dict() for t in self._repo.list_all(status, limit, offset)]

    def get_task(self, task_id: str):
        task = self._repo.get_by_id(task_id)
        return task.to_dict() if task else None

    def create_task(self, task_type: str, payload: dict):
        task = TaskRecord(type=task_type, status="pending", payload=payload)
        task.id = self._repo.create(task)
        return task.to_dict()

    def update_task_status(self, task_id: str, status: str, result: dict = None, error_message: str = "", progress: int = 0):
        self._repo.update_status(task_id, status, result, error_message, progress)
        return True

    def delete_task(self, task_id: str):
        self._repo.delete(task_id)
        return True
