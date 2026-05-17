"""Collection Handler - 收藏夹管理（薄适配层）"""
from core.request import Request, Response
from domain.exceptions import EntityNotFoundError


def make_handlers(collection_service):
    async def list_collections(request: Request) -> Response:
        return Response.json({"items": collection_service.list_collections()})

    async def get_collection(request: Request) -> Response:
        collection_id = request.path_params.get("id", "")
        collection = collection_service.get_collection(collection_id)
        if not collection:
            return Response.not_found("Collection not found")
        return Response.json(collection)

    async def create_collection(request: Request) -> Response:
        data = request.json()
        collection = collection_service.create_collection(data)
        return Response.json(collection, status=201)

    async def update_collection(request: Request) -> Response:
        collection_id = request.path_params.get("id", "")
        data = request.json()
        collection = collection_service.update_collection(collection_id, data)
        if not collection:
            return Response.not_found("Collection not found")
        return Response.json(collection)

    async def delete_collection(request: Request) -> Response:
        collection_id = request.path_params.get("id", "")
        collection_service.delete_collection(collection_id)
        return Response.json({"success": True})

    async def add_paper_to_collection(request: Request) -> Response:
        collection_id = request.path_params.get("id", "")
        data = request.json()
        collection_service.add_paper(collection_id, data.get("paperId"), data.get("notes", ""))
        return Response.json({"success": True})

    async def remove_paper_from_collection(request: Request) -> Response:
        collection_id = request.path_params.get("id", "")
        paper_id = request.path_params.get("paperId", "")
        collection_service.remove_paper(collection_id, paper_id)
        return Response.json({"success": True})

    return {
        "list_collections": list_collections,
        "get_collection": get_collection,
        "create_collection": create_collection,
        "update_collection": update_collection,
        "delete_collection": delete_collection,
        "add_paper_to_collection": add_paper_to_collection,
        "remove_paper_from_collection": remove_paper_from_collection,
    }
