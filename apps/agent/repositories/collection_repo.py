"""Collection Repository"""
from application.ports.repositories import ICollectionRepository
import json
import uuid
from datetime import datetime

from core.storage import Storage
from models.collection import Collection


class CollectionRepository(ICollectionRepository):
    def __init__(self, storage: Storage):
        self.storage = storage

    def create(self, collection: Collection) -> str:
        cid = collection.id or str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        self.storage.execute(
            "INSERT INTO collections (id, name, description, color, user_id, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (cid, collection.name, collection.description, collection.color, collection.user_id, now),
        )
        return cid

    def get_by_id(self, collection_id: str) -> Collection | None:
        row = self.storage.fetchone("SELECT * FROM collections WHERE id = ?", (collection_id,))
        return Collection.from_db_row(row) if row else None

    def list_all(self) -> list[Collection]:
        rows = self.storage.fetchall("SELECT * FROM collections ORDER BY created_at DESC")
        return [Collection.from_db_row(r) for r in rows]

    def update(self, collection: Collection) -> None:
        self.storage.execute(
            "UPDATE collections SET name = ?, description = ?, color = ? WHERE id = ?",
            (collection.name, collection.description, collection.color, collection.id),
        )

    def delete(self, collection_id: str) -> None:
        self.storage.execute("DELETE FROM paper_collections WHERE collection_id = ?", (collection_id,))
        self.storage.execute("DELETE FROM collections WHERE id = ?", (collection_id,))

    def add_paper(self, collection_id: str, paper_id: str, notes: str = "") -> None:
        self.storage.execute(
            "INSERT OR REPLACE INTO paper_collections (paper_id, collection_id, notes) VALUES (?, ?, ?)",
            (paper_id, collection_id, notes),
        )

    def remove_paper(self, collection_id: str, paper_id: str) -> None:
        self.storage.execute(
            "DELETE FROM paper_collections WHERE collection_id = ? AND paper_id = ?",
            (collection_id, paper_id),
        )

    def list_papers(self, collection_id: str) -> list[dict]:
        rows = self.storage.fetchall(
            "SELECT p.* FROM papers p JOIN paper_collections pc ON p.id = pc.paper_id WHERE pc.collection_id = ? ORDER BY p.created_at DESC",
            (collection_id,),
        )
        from models.paper import Paper
        return [Paper.from_db_row(r).to_dict() for r in rows]
