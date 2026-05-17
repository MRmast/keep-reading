"""Reading Progress model"""
from dataclasses import dataclass


@dataclass
class ReadingProgress:
    id: str = ""
    paper_id: str = ""
    user_id: str = ""
    current_page: int = 0
    total_pages: int = 0
    percentage: float = 0.0
    last_read_at: str = ""

    @classmethod
    def from_db_row(cls, row: dict):
        return cls(
            id=row.get("id", ""),
            paper_id=row.get("paper_id", ""),
            user_id=row.get("user_id", ""),
            current_page=row.get("current_page", 0) or 0,
            total_pages=row.get("total_pages", 0) or 0,
            percentage=row.get("percentage", 0.0) or 0.0,
            last_read_at=row.get("last_read_at", ""),
        )

    def to_dict(self):
        return {
            "id": self.id,
            "paperId": self.paper_id,
            "currentPage": self.current_page,
            "totalPages": self.total_pages,
            "percentage": self.percentage,
            "lastReadAt": self.last_read_at,
        }
