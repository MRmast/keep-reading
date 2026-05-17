"""Reading Progress Service"""
from models.reading_progress import ReadingProgress
from application.ports.repositories import IReadingProgressRepository


class ReadingProgressService:
    def __init__(self, repo: IReadingProgressRepository):
        self._repo = repo

    def get_progress(self, paper_id: str, user_id: str = ""):
        progress = self._repo.get(paper_id, user_id)
        return progress.to_dict() if progress else None

    def save_progress(self, data: dict):
        progress = ReadingProgress(
            paper_id=data.get("paperId", ""),
            user_id=data.get("userId", ""),
            current_page=data.get("currentPage", 0),
            total_pages=data.get("totalPages", 0),
            percentage=data.get("percentage", 0.0),
        )
        progress.id = self._repo.upsert(progress)
        return progress.to_dict()

    def list_by_user(self, user_id: str = "", limit: int = 50):
        return [p.to_dict() for p in self._repo.list_by_user(user_id, limit)]

    def delete_progress(self, paper_id: str, user_id: str = ""):
        self._repo.delete(paper_id, user_id)
        return True
