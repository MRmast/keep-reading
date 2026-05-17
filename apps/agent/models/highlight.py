"""Highlight model"""
from dataclasses import dataclass


@dataclass
class Highlight:
    id: str = ""
    paper_id: str = ""
    user_id: str = ""
    text: str = ""
    color: str = "#FFD700"
    page_number: int = 0
    position: str = ""
    note: str = ""
    created_at: str = ""

    @classmethod
    def from_db_row(cls, row: dict):
        return cls(
            id=row.get("id", ""), paper_id=row.get("paper_id", ""),
            user_id=row.get("user_id", ""), text=row.get("text", ""),
            color=row.get("color", "#FFD700"),
            page_number=row.get("page_number", 0) or 0,
            position=row.get("position", ""),
            note=row.get("note", ""),
            created_at=row.get("created_at", ""),
        )

    def to_dict(self):
        return {
            "id": self.id, "paperId": self.paper_id,
            "text": self.text, "color": self.color,
            "pageNumber": self.page_number, "note": self.note,
            "createdAt": self.created_at,
        }
