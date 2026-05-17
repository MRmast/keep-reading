"""Short-term Memory - 短时记忆（内存中）"""
import time
from dataclasses import dataclass, field
from typing import Any


@dataclass
class MemoryEntry:
    role: str
    content: str
    timestamp: float = field(default_factory=time.time)
    metadata: dict = field(default_factory=dict)
    importance: float = 1.0  # 重要性分数，用于压缩决策


class ShortTermMemory:
    """短时记忆：存储当前会话的对话上下文

    特点：
    - 内存中存储，不持久化
    - 有最大条目限制，超出时触发压缩或丢弃
    - 支持按重要性排序
    """

    def __init__(self, max_entries: int = 50):
        self._entries: list[MemoryEntry] = []
        self._max_entries = max_entries
        self._session_start = time.time()

    def add(self, entry: MemoryEntry) -> None:
        self._entries.append(entry)
        if len(self._entries) > self._max_entries:
            # 移除最早的不重要条目
            self._entries.sort(key=lambda e: (e.importance, e.timestamp))
            self._entries = self._entries[-self._max_entries:]

    def add_message(self, role: str, content: str, metadata: dict = None, importance: float = 1.0) -> None:
        self.add(MemoryEntry(role=role, content=content, metadata=metadata or {}, importance=importance))

    def add_thought(self, content: str, importance: float = 1.0) -> None:
        self.add(MemoryEntry(role="thought", content=content, importance=importance))

    def add_observation(self, content: str, importance: float = 1.0) -> None:
        self.add(MemoryEntry(role="observation", content=content, importance=importance))

    def get_context(self, max_entries: int = None) -> list[dict]:
        entries = sorted(self._entries, key=lambda e: e.timestamp)
        if max_entries:
            entries = entries[-max_entries:]
        return [
            {"role": e.role, "content": e.content, "timestamp": e.timestamp, "importance": e.importance}
            for e in entries
        ]

    def get_entries(self) -> list[MemoryEntry]:
        return self._entries.copy()

    def clear(self) -> None:
        self._entries.clear()
        self._session_start = time.time()

    def size(self) -> int:
        return len(self._entries)

    def token_estimate(self) -> int:
        """估算 token 数量（粗略估计）"""
        total_chars = sum(len(e.content) for e in self._entries)
        return total_chars // 4  # 粗略估算：每个 token 约 4 个字符

    def get_round_count(self) -> int:
        """计算对话轮数（user + assistant 各一条为一轮）"""
        user_count = sum(1 for e in self._entries if e.role == "user")
        assistant_count = sum(1 for e in self._entries if e.role == "assistant")
        return min(user_count, assistant_count)

    def is_full(self, round_threshold: int = 10) -> bool:
        """按对话轮数判断是否触发压缩（每轮 = user 问 + assistant 答）"""
        return self.get_round_count() >= round_threshold
