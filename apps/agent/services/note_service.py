"""Note Service"""
from models.note import Note
from application.ports.repositories import INoteRepository


class NoteService:
    def __init__(self, repo: INoteRepository):
        self._repo = repo

    def list_notes(self, paper_id: str):
        return [n.to_dict() for n in self._repo.list_by_paper(paper_id)]

    def create_note(self, data: dict):
        note = Note(paper_id=data.get("paperId"), user_id=data.get("userId"),
                    content=data.get("content"), page_number=data.get("pageNumber", 0),
                    position=data.get("position"))
        note.id = self._repo.create(note)
        return note.to_dict()

    def delete_note(self, note_id: str):
        self._repo.delete(note_id)
        return True
