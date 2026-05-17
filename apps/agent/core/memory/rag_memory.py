"""RAG Memory - 论文知识库（手动向量检索）"""
import json
import math
import os
import re
import time
from typing import Any

from core.memory.html_store import HTMLDocument, HTMLStore


class SimpleVectorIndex:
    """手动 TF-IDF 向量索引

    不使用任何外部库，纯 Python 实现：
    - 分词（正则提取英文单词和中文字符）
    - TF-IDF 计算
    - 余弦相似度检索
    """

    def __init__(self):
        self.doc_count = 0
        self.docs: dict[str, dict] = {}  # doc_id -> {tf, text_length, metadata}
        self.idf: dict[str, float] = {}

    def _tokenize(self, text: str) -> list[str]:
        """分词：英文单词 + 中文字符"""
        # 提取英文单词
        words = re.findall(r'\b[a-zA-Z]{2,}\b', text.lower())
        # 提取中文字符序列（2-8 字）
        chinese = re.findall(r'[一-鿿]{2,8}', text)
        return words + chinese

    def _compute_tf(self, tokens: list[str]) -> dict[str, float]:
        tf = {}
        for t in tokens:
            tf[t] = tf.get(t, 0) + 1
        total = len(tokens)
        if total == 0:
            return {}
        return {t: c / total for t, c in tf.items()}

    def _update_idf(self) -> None:
        """重新计算 IDF"""
        doc_freq = {}
        for doc in self.docs.values():
            for term in doc["tf"]:
                doc_freq[term] = doc_freq.get(term, 0) + 1

        self.idf = {}
        for term, freq in doc_freq.items():
            self.idf[term] = math.log((self.doc_count + 1) / (freq + 0.5))

    def add_document(self, doc_id: str, text: str, metadata: dict = None) -> None:
        tokens = self._tokenize(text)
        tf = self._compute_tf(tokens)

        is_new = doc_id not in self.docs
        self.docs[doc_id] = {
            "tf": tf,
            "text_length": len(text),
            "metadata": metadata or {},
        }

        if is_new:
            self.doc_count += 1

        self._update_idf()

    def _compute_vector(self, tf: dict[str, float]) -> dict[str, float]:
        return {term: tf[term] * self.idf.get(term, 0) for term in tf}

    def _cosine_similarity(self, v1: dict[str, float], v2: dict[str, float]) -> float:
        dot = sum(v1[t] * v2.get(t, 0) for t in v1)
        norm1 = math.sqrt(sum(x * x for x in v1.values()))
        norm2 = math.sqrt(sum(x * x for x in v2.values()))
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return dot / (norm1 * norm2)

    def search(self, query: str, top_k: int = 5) -> list[tuple[str, float, dict]]:
        """检索最相关的文档"""
        query_tokens = self._tokenize(query)
        query_tf = self._compute_tf(query_tokens)
        query_vec = self._compute_vector(query_tf)

        scores = []
        for doc_id, doc in self.docs.items():
            doc_vec = self._compute_vector(doc["tf"])
            score = self._cosine_similarity(query_vec, doc_vec)
            if score > 0:
                scores.append((doc_id, score, doc["metadata"]))

        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]

    def to_dict(self) -> dict:
        return {
            "doc_count": self.doc_count,
            "docs": self.docs,
            "idf": self.idf,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SimpleVectorIndex":
        idx = cls()
        idx.doc_count = data.get("doc_count", 0)
        idx.docs = data.get("docs", {})
        idx.idf = {k: float(v) for k, v in data.get("idf", {}).items()}
        return idx


class RAGMemory:
    """RAG 记忆层：论文知识库

    存储所有读过的论文，支持向量检索。
    数据以 HTML 文件存储，向量索引以 JSON 存储。
    """

    def __init__(self, storage_dir: str = "data/memory/rag"):
        self.storage_dir = storage_dir
        self.store = HTMLStore(os.path.join(storage_dir, "papers"))
        self.index_path = os.path.join(storage_dir, "vector_index.json")
        self.index = SimpleVectorIndex()
        self._load_index()

        # 聚合 HTML 文件路径
        self.corpus_path = os.path.join(storage_dir, "corpus.html")

    def _load_index(self) -> None:
        if os.path.exists(self.index_path):
            with open(self.index_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.index = SimpleVectorIndex.from_dict(data)

    def _save_index(self) -> None:
        os.makedirs(self.storage_dir, exist_ok=True)
        with open(self.index_path, "w", encoding="utf-8") as f:
            json.dump(self.index.to_dict(), f, ensure_ascii=False, indent=2)

    def add_paper(self, paper_id: str, title: str, abstract: str, text: str,
                  topics: list = None, tags: list = None, key_points: list = None) -> None:
        """添加论文到 RAG 知识库"""
        now = time.strftime("%Y-%m-%d %H:%M:%S")

        # 构建检索文本（标题 + 摘要 + 前 5000 字 + 关键要点）
        searchable_text = f"{title}\n{abstract}\n"
        if key_points:
            searchable_text += "\n".join(key_points) + "\n"
        searchable_text += text[:5000]

        # 构建 HTML 文档
        topics_html = ""
        if topics:
            topics_html = "\n".join(f'<span class="topic">{t}</span>' for t in topics)

        key_points_html = ""
        if key_points:
            key_points_html = "\n".join(f'<li>{kp}</li>' for kp in key_points)

        content = f"""
        <section class="paper-entry" data-paper-id="{paper_id}">
            <header>
                <h2>{title}</h2>
                <div class="topics">{topics_html}</div>
            </header>
            <div class="abstract">
                <h3>Abstract</h3>
                <p>{abstract}</p>
            </div>
            <div class="key-points">
                <h3>Key Points</h3>
                <ul>{key_points_html}</ul>
            </div>
            <div class="full-text" style="display:none">
                <pre>{text[:10000]}</pre>
            </div>
        </section>
        """

        doc = HTMLDocument(
            id=paper_id,
            title=title,
            content=content,
            doc_type="paper",
            created_at=now,
            metadata={
                "topics": topics or [],
                "tags": tags or [],
                "abstract": abstract,
                "has_full_text": len(text) > 0,
            },
        )

        self.store.save(doc)

        # 更新向量索引
        self.index.add_document(
            doc_id=paper_id,
            text=searchable_text,
            metadata={
                "title": title,
                "abstract": abstract,
                "topics": topics or [],
                "tags": tags or [],
            },
        )
        self._save_index()

        # 更新聚合文件
        self._rebuild_corpus()

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        """检索相关论文"""
        results = self.index.search(query, top_k)
        output = []
        for doc_id, score, metadata in results:
            doc = self.store.load(doc_id)
            output.append({
                "paper_id": doc_id,
                "score": round(score, 4),
                "title": metadata.get("title", ""),
                "abstract": metadata.get("abstract", ""),
                "topics": metadata.get("topics", []),
                "tags": metadata.get("tags", []),
                "content": doc.content if doc else "",
            })
        return output

    def get_paper(self, paper_id: str) -> dict | None:
        """获取单篇论文"""
        doc = self.store.load(paper_id)
        if not doc:
            return None
        return {
            "paper_id": doc.id,
            "title": doc.title,
            "content": doc.content,
            "metadata": doc.metadata,
        }

    def _rebuild_corpus(self) -> None:
        """重建聚合 HTML 文件"""
        docs = self.store.list_all()
        if not docs:
            return

        sections = [d.content for d in docs]
        corpus_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>Paper Corpus ({len(docs)} papers)</title>
    <style>
        body {{ font-family: sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; }}
        .paper-entry {{ border: 1px solid #e0e0e0; margin: 20px 0; padding: 20px; border-radius: 8px; }}
        .topic {{ display: inline-block; background: #e8f5e9; color: #2e7d32; padding: 2px 10px; border-radius: 12px; margin: 2px; font-size: 12px; }}
    </style>
</head>
<body>
    <h1>Paper Corpus ({len(docs)} papers)</h1>
    <p>Last updated: {time.strftime("%Y-%m-%d %H:%M:%S")}</p>
    {''.join(sections)}
</body>
</html>"""

        with open(self.corpus_path, "w", encoding="utf-8") as f:
            f.write(corpus_html)

    def stats(self) -> dict:
        return {
            "total_papers": self.index.doc_count,
            "vocabulary_size": len(self.index.idf),
            "corpus_path": self.corpus_path,
        }
