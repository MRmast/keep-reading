"""Task model"""
import json
from dataclasses import dataclass, field


@dataclass
class TaskRecord:
    id: str = ""
    type: str = ""
    status: str = ""
    payload: dict = field(default_factory=dict)
    result: dict = field(default_factory=dict)
    error_message: str = ""
    progress: int = 0
    created_at: str = ""
    updated_at: str = ""

    @classmethod
    def from_db_row(cls, row: dict):
        def parse_dict(text):
            try:
                return json.loads(text) if text else {}
            except:
                return {}
        return cls(
            id=row.get("id", ""), type=row.get("type", ""),
            status=row.get("status", ""), payload=parse_dict(row.get("payload")),
            result=parse_dict(row.get("result")),
            error_message=row.get("error_message", ""),
            progress=row.get("progress", 0) or 0,
            created_at=row.get("created_at", ""),
            updated_at=row.get("updated_at", ""),
        )

    def to_dict(self):
        return {
            "id": self.id, "type": self.type, "status": self.status,
            "progress": self.progress, "result": self.result,
            "errorMessage": self.error_message,
            "createdAt": self.created_at, "updatedAt": self.updated_at,
        }
