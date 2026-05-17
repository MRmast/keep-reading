"""Highlight Service"""
from models.highlight import Highlight
from application.ports.repositories import IHighlightRepository


class HighlightService:
    def __init__(self, repo: IHighlightRepository):
        self._repo = repo

    def list_highlights(self, paper_id: str):
        return [h.to_dict() for h in self._repo.list_by_paper(paper_id)]

    def create_highlight(self, data: dict):
        highlight = Highlight(paper_id=data.get("paperId"), user_id=data.get("userId"),
                             text=data.get("text"), color=data.get("color", "#FFD700"),
                             page_number=data.get("pageNumber", 0), position=data.get("position"),
                             note=data.get("note"))
        highlight.id = self._repo.create(highlight)
        return highlight.to_dict()

    def delete_highlight(self, highlight_id: str):
        self._repo.delete(highlight_id)
        return True
