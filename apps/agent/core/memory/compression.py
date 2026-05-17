"""Memory Compression - 记忆压缩组件

参考 OpenClaw 记忆压缩设计：
1. 短时记忆溢出时，触发压缩
2. 将相关记忆聚类并摘要
3. 将摘要存入长期记忆
4. 旧的长期记忆定期归档
"""
import time
import uuid
from typing import Any

from core.memory.html_store import HTMLDocument


class MemoryCompressor:
    """记忆压缩器"""

    def __init__(self, compression_threshold: int = 10):
        """compression_threshold: 对话轮数阈值（每轮 = user 问 + assistant 答）"""
        self.compression_threshold = compression_threshold

    async def compress_short_term(self, short_term, long_term) -> list[str]:
        """压缩短时记忆到长期记忆

        触发条件：对话轮数达到阈值（每轮 = user 问 + assistant 答）
        策略：
        1. 按角色聚类（user/assistant/thought/observation）
        2. 对每个聚类生成摘要
        3. 将摘要存入长期记忆
        4. 清空短时记忆
        """
        if short_term.get_round_count() < self.compression_threshold:
            return []

        # 按角色聚类
        clusters = {}
        for entry in short_term.get_entries():
            role = entry.role
            if role not in clusters:
                clusters[role] = []
            clusters[role].append(entry)

        saved_ids = []
        for role, cluster in clusters.items():
            if len(cluster) < 3:
                continue

            # 生成摘要
            summary = self._summarize_cluster(role, cluster)
            mem_id = long_term.save_memory(
                title=f"Compressed Memory: {role} ({len(cluster)} entries)",
                content=summary,
                memory_type="compressed",
                tags=["compressed", role],
                metadata={
                    "source_count": len(cluster),
                    "original_roles": [e.role for e in cluster],
                    "time_range": {
                        "start": min(e.timestamp for e in cluster),
                        "end": max(e.timestamp for e in cluster),
                    },
                },
            )
            saved_ids.append(mem_id)

        # 清空短时记忆
        short_term.clear()
        return saved_ids

    def _summarize_cluster(self, role: str, entries: list) -> str:
        """为聚类生成摘要 HTML"""
        # 提取关键内容（去重、去短）
        contents = []
        seen = set()
        for entry in entries:
            text = entry.content.strip()
            if len(text) > 20 and text not in seen:
                contents.append(text)
                seen.add(text)

        # 生成时间线
        timeline_items = []
        for entry in entries:
            time_str = time.strftime("%H:%M:%S", time.localtime(entry.timestamp))
            timeline_items.append(f"""
            <li>
                <time>{time_str}</time>
                <span class="role">{entry.role}</span>
                <p>{self._escape_html(entry.content[:200])}</p>
            </li>
            """)

        summary = f"""
        <div class="compression-summary">
            <h2>Memory Cluster: {role}</h2>
            <div class="stats">
                <p><strong>Total entries:</strong> {len(entries)}</p>
                <p><strong>Unique contents:</strong> {len(contents)}</p>
                <p><strong>Time span:</strong> {self._format_duration(entries[0].timestamp, entries[-1].timestamp)}</p>
            </div>
            <div class="key-contents">
                <h3>Key Contents</h3>
                <ul>
                    {''.join(f'<li>{self._escape_html(c[:300])}</li>' for c in contents[:10])}
                </ul>
            </div>
            <div class="timeline">
                <h3>Timeline</h3>
                <ul>
                    {''.join(timeline_items[:20])}
                </ul>
            </div>
        </div>
        """
        return summary

    def compress_long_term(self, long_term, archive_dir: str = "data/memory/archive") -> int:
        """压缩长期记忆：将旧的记忆归档

        策略：
        1. 找出超过 30 天的记忆
        2. 按周/月聚类
        3. 生成归档 HTML 文件
        """
        import os
        os.makedirs(archive_dir, exist_ok=True)

        all_memories = long_term.list_all(limit=1000)
        now = time.time()
        old_memories = []

        for mem in all_memories:
            created = mem.get("created_at", "")
            try:
                ts = time.mktime(time.strptime(created, "%Y-%m-%d %H:%M:%S"))
                if now - ts > 30 * 24 * 3600:  # 30 天
                    old_memories.append(mem)
            except:
                continue

        if not old_memories:
            return 0

        # 按月份归档
        months = {}
        for mem in old_memories:
            created = mem.get("created_at", "")[:7]  # YYYY-MM
            if created not in months:
                months[created] = []
            months[created].append(mem)

        archived = 0
        for month, mems in months.items():
            archive_id = f"archive_{month}"
            sections = []
            for mem in mems:
                doc = long_term.store.load(mem["id"])
                if doc:
                    sections.append(f"""
                    <article>
                        <h3>{doc.title}</h3>
                        <p>Type: {doc.doc_type} | Date: {doc.created_at}</p>
                        <div>{doc.content[:1000]}</div>
                    </article>
                    """)
                    long_term.delete_memory(mem["id"])
                    archived += 1

            archive_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Memory Archive - {month}</title>
    <style>
        body {{ font-family: sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; }}
        article {{ border: 1px solid #ddd; margin: 15px 0; padding: 15px; border-radius: 8px; }}
    </style>
</head>
<body>
    <h1>Memory Archive - {month} ({len(mems)} entries)</h1>
    {''.join(sections)}
</body>
</html>"""

            archive_path = os.path.join(archive_dir, f"{archive_id}.html")
            with open(archive_path, "w", encoding="utf-8") as f:
                f.write(archive_html)

        return archived

    @staticmethod
    def _escape_html(text: str) -> str:
        return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    @staticmethod
    def _format_duration(start: float, end: float) -> str:
        diff = end - start
        if diff < 60:
            return f"{int(diff)}s"
        if diff < 3600:
            return f"{int(diff/60)}m"
        return f"{diff/3600:.1f}h"
