"""Memory System - 3 Layer Architecture"""
import os

from application.ports.infrastructure import IMemoryManager
from core.memory.short_term import ShortTermMemory
from core.memory.long_term import LongTermMemory
from core.memory.rag_memory import RAGMemory
from core.memory.compression import MemoryCompressor


class MemoryManager(IMemoryManager):
    """三层记忆管理器

    通过构造函数注入各层实现，禁止内部直接实例化。
    """

    def __init__(
        self,
        short_term: ShortTermMemory,
        long_term: LongTermMemory,
        rag: RAGMemory,
        compressor: MemoryCompressor,
    ):
        self.short_term = short_term
        self.long_term = long_term
        self.rag = rag
        self.compressor = compressor

    def add_message(self, role: str, content: str, metadata: dict = None) -> None:
        self.short_term.add_message(role, content, metadata)

    def add_system_message(self, content: str) -> None:
        self.short_term.add_message("system", content)

    def add_user_message(self, content: str) -> None:
        self.short_term.add_message("user", content)

    def get_context(self, max_entries: int = None) -> list[dict]:
        return self.short_term.get_context(max_entries)

    def clear_session(self) -> None:
        self.short_term.clear()

    async def compress(self) -> None:
        await self.compressor.compress_short_term(self.short_term, self.long_term)

    def search_rag(self, query: str, top_k: int = 5) -> list[dict]:
        return self.rag.search(query, top_k)

    def add_paper_to_rag(self, paper_id: str, title: str, abstract: str, text: str,
                         topics: list = None, tags: list = None, key_points: list = None) -> None:
        self.rag.add_paper(paper_id, title, abstract, text, topics, tags, key_points)

    def get_stats(self) -> dict:
        return {
            "shortTerm": {
                "entries": self.short_term.size(),
                "tokenEstimate": self.short_term.token_estimate(),
                "isFull": self.short_term.is_full(),
            },
            "longTerm": {"totalMemories": len(self.long_term.list_all())},
            "rag": self.rag.stats(),
        }

    def save_long_term(self, title: str, content: str, memory_type: str, tags: list, metadata: dict = None) -> str:
        return self.long_term.save_memory(title, content, memory_type, tags, metadata)

    def search_long_term_by_type(self, memory_type: str) -> list[dict]:
        return self.long_term.search_by_type(memory_type)

    def load_long_term_document(self, doc_id: str):
        return self.long_term.store.load(doc_id)
