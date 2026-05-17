"""Collection Service"""
from models.collection import Collection
from application.ports.repositories import ICollectionRepository


class CollectionService:
    def __init__(self, repo: ICollectionRepository):
        self._repo = repo

    def list_collections(self):
        return [c.to_dict() for c in self._repo.list_all()]

    def get_collection(self, collection_id: str):
        collection = self._repo.get_by_id(collection_id)
        if not collection:
            return None
        data = collection.to_dict()
        data["papers"] = self._repo.list_papers(collection_id)
        return data

    def create_collection(self, data: dict):
        collection = Collection(
            name=data.get("name", ""),
            description=data.get("description", ""),
            color=data.get("color", "#3B82F6"),
            user_id=data.get("userId", ""),
        )
        collection.id = self._repo.create(collection)
        return collection.to_dict()

    def update_collection(self, collection_id: str, data: dict):
        collection = self._repo.get_by_id(collection_id)
        if not collection:
            return None
        collection.name = data.get("name", collection.name)
        collection.description = data.get("description", collection.description)
        collection.color = data.get("color", collection.color)
        self._repo.update(collection)
        return collection.to_dict()

    def delete_collection(self, collection_id: str):
        self._repo.delete(collection_id)
        return True

    def add_paper(self, collection_id: str, paper_id: str, notes: str = ""):
        self._repo.add_paper(collection_id, paper_id, notes)
        return True

    def remove_paper(self, collection_id: str, paper_id: str):
        self._repo.remove_paper(collection_id, paper_id)
        return True
