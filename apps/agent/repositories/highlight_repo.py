"""Highlight Repository"""
from application.ports.repositories import IHighlightRepository
import uuid
from datetime import datetime

from core.storage import Storage
from models.highlight import Highlight


class HighlightRepository(IHighlightRepository):
    def __init__(self, storage: Storage):
        self.storage = storage

    def create(self, highlight: Highlight) -> str:
        hid = highlight.id or str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        self.storage.execute(
            "INSERT INTO highlights (id, paper_id, user_id, text, color, page_number, position, note, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (hid, highlight.paper_id, highlight.user_id, highlight.text, highlight.color, highlight.page_number, highlight.position, highlight.note, now),
        )
        return hid

    def list_by_paper(self, paper_id: str) -> list[Highlight]:
        rows = self.storage.fetchall("SELECT * FROM highlights WHERE paper_id = ? ORDER BY created_at DESC", (paper_id,))
        return [Highlight.from_db_row(r) for r in rows]

    def delete(self, highlight_id: str) -> None:
        self.storage.execute("DELETE FROM highlights WHERE id = ?", (highlight_id,))
