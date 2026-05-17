"""Task Repository"""
from application.ports.repositories import ITaskRepository
import json
import uuid
from datetime import datetime

from core.storage import Storage
from models.task import TaskRecord


class TaskRepository(ITaskRepository):
    def __init__(self, storage: Storage):
        self.storage = storage

    def create(self, task: TaskRecord) -> str:
        tid = task.id or str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        self.storage.execute(
            "INSERT INTO tasks (id, type, status, payload, result, error_message, progress, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (tid, task.type, task.status, json.dumps(task.payload), json.dumps(task.result), task.error_message, task.progress, now, now),
        )
        return tid

    def get_by_id(self, task_id: str) -> TaskRecord | None:
        row = self.storage.fetchone("SELECT * FROM tasks WHERE id = ?", (task_id,))
        return TaskRecord.from_db_row(row) if row else None

    def list_all(self, status: str = None, limit: int = 50, offset: int = 0) -> list[TaskRecord]:
        if status:
            rows = self.storage.fetchall(
                "SELECT * FROM tasks WHERE status = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (status, limit, offset),
            )
        else:
            rows = self.storage.fetchall(
                "SELECT * FROM tasks ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (limit, offset),
            )
        return [TaskRecord.from_db_row(r) for r in rows]

    def update_status(self, task_id: str, status: str, result: dict = None, error_message: str = "", progress: int = 0) -> None:
        now = datetime.utcnow().isoformat()
        self.storage.execute(
            "UPDATE tasks SET status = ?, result = ?, error_message = ?, progress = ?, updated_at = ? WHERE id = ?",
            (status, json.dumps(result or {}), error_message, progress, now, task_id),
        )

    def delete(self, task_id: str) -> None:
        self.storage.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
