"""Memory Service - 记忆系统业务逻辑"""
from application.ports.infrastructure import IMemoryManager


class MemoryService:
    """记忆系统服务"""

    def __init__(self, memory_manager: IMemoryManager):
        self._memory = memory_manager

    def get_stats(self) -> dict:
        return self._memory.get_stats()

    async def compress(self) -> dict:
        await self._memory.compress()
        return {"success": True}

    def search_rag(self, query: str, top_k: int = 5) -> list[dict]:
        return self._memory.search_rag(query, top_k)

    def get_long_term_memories(self, tag: str | None = None, limit: int = 100) -> list[dict]:
        if tag:
            # Search by tag through memory manager
            memories = self._memory.search_long_term_by_type("")
            return [m for m in memories if tag in m.get("tags", [])][:limit]
        return self._memory.search_long_term_by_type("")[:limit]
