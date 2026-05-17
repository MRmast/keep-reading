"""Reading Progress Repository"""
from application.ports.repositories import IReadingProgressRepository
import uuid
from datetime import datetime

from core.storage import Storage
from models.reading_progress import ReadingProgress


class ReadingProgressRepository(IReadingProgressRepository):
    def __init__(self, storage: Storage):
        self.storage = storage

    def upsert(self, progress: ReadingProgress) -> str:
        now = datetime.utcnow().isoformat()
        existing = self.storage.fetchone(
            "SELECT id FROM reading_progress WHERE paper_id = ? AND user_id = ?",
            (progress.paper_id, progress.user_id),
        )
        if existing:
            self.storage.execute(
                "UPDATE reading_progress SET current_page = ?, total_pages = ?, percentage = ?, last_read_at = ? WHERE id = ?",
                (progress.current_page, progress.total_pages, progress.percentage, now, existing["id"]),
            )
            return existing["id"]
        rid = progress.id or str(uuid.uuid4())
        self.storage.execute(
            "INSERT INTO reading_progress (id, paper_id, user_id, current_page, total_pages, percentage, last_read_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (rid, progress.paper_id, progress.user_id, progress.current_page, progress.total_pages, progress.percentage, now),
        )
        return rid

    def get(self, paper_id: str, user_id: str = "") -> ReadingProgress | None:
        row = self.storage.fetchone(
            "SELECT * FROM reading_progress WHERE paper_id = ? AND user_id = ?",
            (paper_id, user_id),
        )
        return ReadingProgress.from_db_row(row) if row else None

    def list_by_user(self, user_id: str = "", limit: int = 50) -> list[ReadingProgress]:
        rows = self.storage.fetchall(
            "SELECT * FROM reading_progress WHERE user_id = ? ORDER BY last_read_at DESC LIMIT ?",
            (user_id, limit),
        )
        return [ReadingProgress.from_db_row(r) for r in rows]

    def delete(self, paper_id: str, user_id: str = "") -> None:
        self.storage.execute(
            "DELETE FROM reading_progress WHERE paper_id = ? AND user_id = ?",
            (paper_id, user_id),
        )
