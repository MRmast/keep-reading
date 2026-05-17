"""HTML File Storage Base"""
import os
import re
import time
from dataclasses import dataclass, field
from typing import Any


@dataclass
class HTMLDocument:
    id: str
    title: str
    content: str
    doc_type: str = "memory"
    created_at: str = ""
    updated_at: str = ""
    metadata: dict = field(default_factory=dict)

    def to_html(self) -> str:
        meta_tags = "\n".join(
            f'    <meta name="{k}" content="{self._escape(str(v))}" />'
            for k, v in self.metadata.items()
        )
        return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>{self._escape(self.title)}</title>
    <meta name="doc_id" content="{self.id}" />
    <meta name="doc_type" content="{self.doc_type}" />
    <meta name="created_at" content="{self.created_at or self._now()}" />
    <meta name="updated_at" content="{self.updated_at or self._now()}" />
{meta_tags}
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; max-width: 800px; margin: 40px auto; padding: 0 20px; line-height: 1.7; color: #333; }}
        h1 {{ color: #1a1a1a; border-bottom: 2px solid #e5e5e5; padding-bottom: 10px; }}
        .metadata {{ background: #f5f5f5; padding: 15px; border-radius: 8px; margin: 20px 0; font-size: 14px; }}
        .content {{ margin-top: 30px; }}
        .tag {{ display: inline-block; background: #e3f2fd; color: #1565c0; padding: 2px 10px; border-radius: 12px; margin: 2px; font-size: 12px; }}
    </style>
</head>
<body>
    <h1>{self._escape(self.title)}</h1>
    <div class="metadata">
        <div><strong>ID:</strong> {self.id}</div>
        <div><strong>Type:</strong> {self.doc_type}</div>
        <div><strong>Created:</strong> {self.created_at or self._now()}</div>
        <div><strong>Updated:</strong> {self.updated_at or self._now()}</div>
        {self._render_tags()}
    </div>
    <div class="content">
        {self.content}
    </div>
</body>
</html>"""

    @staticmethod
    def _escape(text: str) -> str:
        return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

    @staticmethod
    def _now() -> str:
        return time.strftime("%Y-%m-%d %H:%M:%S")

    def _render_tags(self) -> str:
        tags = self.metadata.get("tags", [])
        if not tags:
            return ""
        tag_html = " ".join(f'<span class="tag">{self._escape(t)}</span>' for t in tags)
        return f'<div><strong>Tags:</strong> {tag_html}</div>'

    @classmethod
    def from_html(cls, html_text: str) -> "HTMLDocument":
        # 简单解析 HTML meta 标签
        id_match = re.search(r'<meta name="doc_id" content="([^"]*)"', html_text)
        type_match = re.search(r'<meta name="doc_type" content="([^"]*)"', html_text)
        title_match = re.search(r'<title>(.*?)</title>', html_text, re.DOTALL)
        created_match = re.search(r'<meta name="created_at" content="([^"]*)"', html_text)
        updated_match = re.search(r'<meta name="updated_at" content="([^"]*)"', html_text)

        # 提取 content div
        content_match = re.search(r'<div class="content">(.*?)</div>\s*</body>', html_text, re.DOTALL)
        content = content_match.group(1).strip() if content_match else ""

        return cls(
            id=id_match.group(1) if id_match else "",
            title=title_match.group(1) if title_match else "",
            content=content,
            doc_type=type_match.group(1) if type_match else "memory",
            created_at=created_match.group(1) if created_match else "",
            updated_at=updated_match.group(1) if updated_match else "",
        )


class HTMLStore:
    """HTML 文件存储"""

    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        os.makedirs(base_dir, exist_ok=True)

    def save(self, doc: HTMLDocument) -> str:
        path = os.path.join(self.base_dir, f"{doc.id}.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(doc.to_html())
        return path

    def load(self, doc_id: str) -> HTMLDocument | None:
        path = os.path.join(self.base_dir, f"{doc_id}.html")
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            return HTMLDocument.from_html(f.read())

    def list_all(self) -> list[HTMLDocument]:
        docs = []
        for fname in os.listdir(self.base_dir):
            if fname.endswith(".html"):
                with open(os.path.join(self.base_dir, fname), "r", encoding="utf-8") as f:
                    docs.append(HTMLDocument.from_html(f.read()))
        return docs

    def delete(self, doc_id: str) -> bool:
        path = os.path.join(self.base_dir, f"{doc_id}.html")
        if os.path.exists(path):
            os.remove(path)
            return True
        return False
