"""Note model"""
from dataclasses import dataclass


@dataclass
class Note:
    id: str = ""
    paper_id: str = ""
    user_id: str = ""
    content: str = ""
    page_number: int = 0
    position: str = ""
    created_at: str = ""
    updated_at: str = ""

    @classmethod
    def from_db_row(cls, row: dict):
        return cls(
            id=row.get("id", ""), paper_id=row.get("paper_id", ""),
            user_id=row.get("user_id", ""), content=row.get("content", ""),
            page_number=row.get("page_number", 0) or 0,
            position=row.get("position", ""),
            created_at=row.get("created_at", ""),
            updated_at=row.get("updated_at", ""),
        )

    def to_dict(self):
        return {
            "id": self.id, "paperId": self.paper_id,
            "content": self.content, "pageNumber": self.page_number,
            "position": self.position, "createdAt": self.created_at,
        }
