"""Long-term Memory - 长期记忆（HTML 文件）"""
import os
import time
import uuid
from typing import Any

from core.memory.html_store import HTMLDocument, HTMLStore


class LongTermMemory:
    """长期记忆：持久化存储在 HTML 文件中

    特点：
    - 所有记忆以 HTML 文件形式存储
    - 支持按主题、时间检索
    - 定期归档和压缩
    """

    def __init__(self, storage_dir: str = "data/memory/long_term"):
        self.store = HTMLStore(storage_dir)
        self._index_path = os.path.join(storage_dir, "_index.json")
        self._index = self._load_index()

    def _load_index(self) -> dict:
        import json
        if os.path.exists(self._index_path):
            with open(self._index_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def _save_index(self) -> None:
        import json
        with open(self._index_path, "w", encoding="utf-8") as f:
            json.dump(self._index, f, ensure_ascii=False, indent=2)

    def save_memory(self, title: str, content: str, memory_type: str = "general",
                    tags: list[str] = None, metadata: dict = None) -> str:
        """保存一条长期记忆"""
        mem_id = str(uuid.uuid4())
        now = time.strftime("%Y-%m-%d %H:%M:%S")

        # 构建 HTML 内容
        html_content = f"""
        <section class="memory-entry" data-type="{memory_type}">
            <div class="memory-header">
                <h2>{title}</h2>
                <time datetime="{now}">{now}</time>
            </div>
            <div class="memory-body">
                {content}
            </div>
        </section>
        """

        doc = HTMLDocument(
            id=mem_id,
            title=title,
            content=html_content,
            doc_type=memory_type,
            created_at=now,
            updated_at=now,
            metadata={**(metadata or {}), "tags": tags or [], "memory_type": memory_type},
        )

        self.store.save(doc)
        self._index[mem_id] = {
            "title": title,
            "type": memory_type,
            "tags": tags or [],
            "created_at": now,
        }
        self._save_index()
        return mem_id

    def get_memory(self, mem_id: str) -> dict | None:
        doc = self.store.load(mem_id)
        if not doc:
            return None
        return {
            "id": doc.id,
            "title": doc.title,
            "content": doc.content,
            "type": doc.doc_type,
            "created_at": doc.created_at,
            "metadata": doc.metadata,
        }

    def search_by_tag(self, tag: str) -> list[dict]:
        """按标签搜索记忆"""
        results = []
        for mem_id, info in self._index.items():
            if tag in info.get("tags", []):
                doc = self.store.load(mem_id)
                if doc:
                    results.append({
                        "id": doc.id,
                        "title": doc.title,
                        "type": doc.doc_type,
                        "created_at": doc.created_at,
                    })
        return results

    def search_by_type(self, memory_type: str) -> list[dict]:
        """按类型搜索记忆"""
        results = []
        for mem_id, info in self._index.items():
            if info.get("type") == memory_type:
                doc = self.store.load(mem_id)
                if doc:
                    results.append({
                        "id": doc.id,
                        "title": doc.title,
                        "type": doc.doc_type,
                        "created_at": doc.created_at,
                    })
        return results

    def list_all(self, limit: int = 100) -> list[dict]:
        """列出所有记忆"""
        results = []
        for mem_id in sorted(self._index.keys(), reverse=True)[:limit]:
            doc = self.store.load(mem_id)
            if doc:
                results.append({
                    "id": doc.id,
                    "title": doc.title,
                    "type": doc.doc_type,
                    "created_at": doc.created_at,
                })
        return results

    def delete_memory(self, mem_id: str) -> bool:
        if mem_id in self._index:
            del self._index[mem_id]
            self._save_index()
        return self.store.delete(mem_id)

    def build_summary_file(self) -> str:
        """构建一个汇总 HTML 文件"""
        summary_id = f"summary_{time.strftime('%Y%m%d')}"
        memories = self.list_all(limit=1000)

        sections = []
        for mem in memories:
            doc = self.store.load(mem["id"])
            if doc:
                sections.append(f"""
                <article>
                    <h3><a href="{mem['id']}.html">{doc.title}</a></h3>
                    <p><strong>Type:</strong> {doc.doc_type} | <strong>Date:</strong> {doc.created_at}</p>
                    <div>{doc.content[:500]}...</div>
                </article>
                """)

        summary_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Memory Summary - {time.strftime('%Y-%m-%d')}</title>
    <style>
        body {{ font-family: sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; }}
        article {{ border: 1px solid #ddd; padding: 15px; margin: 15px 0; border-radius: 8px; }}
        h3 {{ margin-top: 0; }}
    </style>
</head>
<body>
    <h1>Memory Summary ({len(memories)} entries)</h1>
    {''.join(sections)}
</body>
</html>"""

        summary_path = os.path.join(self.store.base_dir, f"{summary_id}.html")
        with open(summary_path, "w", encoding="utf-8") as f:
            f.write(summary_html)
        return summary_path
