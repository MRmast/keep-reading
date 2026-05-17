"""Memory Handler - 记忆系统（薄适配层）"""
from core.request import Request, Response


def make_handlers(memory_service):
    async def get_memory_stats(request: Request) -> Response:
        try:
            stats = memory_service.get_stats()
            return Response.json(stats)
        except Exception as e:
            return Response.error(str(e), 500)

    async def compress_memory(request: Request) -> Response:
        try:
            result = await memory_service.compress()
            return Response.json(result)
        except Exception as e:
            return Response.error(str(e), 500)

    async def search_rag(request: Request) -> Response:
        query = request.query_params.get("q", "")
        top_k = int(request.query_params.get("topK", "5"))
        if not query:
            return Response.bad_request("q parameter is required")
        try:
            results = memory_service.search_rag(query, top_k)
            return Response.json({"query": query, "results": results})
        except Exception as e:
            return Response.error(str(e), 500)

    async def get_long_term_memories(request: Request) -> Response:
        tag = request.query_params.get("tag", "")
        limit = int(request.query_params.get("limit", "100"))
        try:
            memories = memory_service.get_long_term_memories(tag, limit)
            return Response.json({"items": memories})
        except Exception as e:
            return Response.error(str(e), 500)

    return {
        "get_memory_stats": get_memory_stats,
        "compress_memory": compress_memory,
        "search_rag": search_rag,
        "get_long_term_memories": get_long_term_memories,
    }
