"""Collection models"""
from dataclasses import dataclass


@dataclass
class Collection:
    id: str = ""
    name: str = ""
    description: str = ""
    color: str = ""
    user_id: str = ""
    created_at: str = ""

    @classmethod
    def from_db_row(cls, row: dict):
        return cls(
            id=row.get("id", ""), name=row.get("name", ""),
            description=row.get("description", ""), color=row.get("color", ""),
            user_id=row.get("user_id", ""), created_at=row.get("created_at", ""),
        )

    def to_dict(self):
        return {
            "id": self.id, "name": self.name,
            "description": self.description, "color": self.color,
            "createdAt": self.created_at,
        }
