"""Note Repository"""
from application.ports.repositories import INoteRepository
import uuid
from datetime import datetime

from core.storage import Storage
from models.note import Note


class NoteRepository(INoteRepository):
    def __init__(self, storage: Storage):
        self.storage = storage

    def create(self, note: Note) -> str:
        nid = note.id or str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        self.storage.execute(
            "INSERT INTO notes (id, paper_id, user_id, content, page_number, position, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (nid, note.paper_id, note.user_id, note.content, note.page_number, note.position, now, now),
        )
        return nid

    def list_by_paper(self, paper_id: str) -> list[Note]:
        rows = self.storage.fetchall("SELECT * FROM notes WHERE paper_id = ? ORDER BY created_at DESC", (paper_id,))
        return [Note.from_db_row(r) for r in rows]

    def delete(self, note_id: str) -> None:
        self.storage.execute("DELETE FROM notes WHERE id = ?", (note_id,))
