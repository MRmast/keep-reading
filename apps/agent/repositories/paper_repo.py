"""Paper Repository"""
from application.ports.repositories import IPaperRepository
import json
import uuid
from datetime import datetime

from core.storage import Storage
from models.paper import Paper, PaperAnalysis


class PaperRepository(IPaperRepository):
    def __init__(self, storage: Storage):
        self.storage = storage

    def create(self, paper: Paper) -> str:
        paper_id = paper.id or str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        self.storage.execute(
            "INSERT INTO papers (id, source, source_id, title, authors, abstract, published_at, pdf_url, source_url, categories, tags, metadata, local_pdf_path, status, topics, innovation_score, relevance_score, user_direction, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (paper_id, paper.source, paper.source_id, paper.title, json.dumps(paper.authors), paper.abstract, paper.published_at, paper.pdf_url, paper.source_url, json.dumps(paper.categories), json.dumps(paper.tags), json.dumps(paper.metadata), paper.local_pdf_path, paper.status, json.dumps(paper.topics), paper.innovation_score, paper.relevance_score, paper.user_direction, now, now),
        )
        return paper_id

    def get_by_id(self, paper_id: str) -> Paper | None:
        row = self.storage.fetchone("SELECT * FROM papers WHERE id = ?", (paper_id,))
        return Paper.from_db_row(row) if row else None

    def list_all(self, offset=0, limit=20, source=None, status=None, search=None):
        where = ["1=1"]
        params = []
        if source:
            where.append("source = ?"); params.append(source)
        if status:
            where.append("status = ?"); params.append(status)
        if search:
            where.append("(title LIKE ? OR abstract LIKE ?)"); params.extend([f"%{search}%", f"%{search}%"])
        wc = " AND ".join(where)
        count = self.storage.fetchone(f"SELECT COUNT(*) as count FROM papers WHERE {wc}", tuple(params))
        total = count["count"] if count else 0
        rows = self.storage.fetchall(f"SELECT * FROM papers WHERE {wc} ORDER BY created_at DESC LIMIT ? OFFSET ?", tuple(params + [limit, offset]))
        return [Paper.from_db_row(r) for r in rows], total

    def update_status(self, paper_id: str, status: str) -> None:
        now = datetime.utcnow().isoformat()
        self.storage.execute("UPDATE papers SET status = ?, updated_at = ? WHERE id = ?", (status, now, paper_id))

    def update_analysis_fields(self, paper_id: str, topics: list = None, innovation_score: float = None, relevance_score: float = None, user_direction: str = None) -> None:
        now = datetime.utcnow().isoformat()
        fields = []
        params = []
        if topics is not None:
            fields.append("topics = ?")
            params.append(json.dumps(topics))
        if innovation_score is not None:
            fields.append("innovation_score = ?")
            params.append(innovation_score)
        if relevance_score is not None:
            fields.append("relevance_score = ?")
            params.append(relevance_score)
        if user_direction is not None:
            fields.append("user_direction = ?")
            params.append(user_direction)
        if not fields:
            return
        sql = f"UPDATE papers SET {', '.join(fields)}, updated_at = ? WHERE id = ?"
        params.extend([now, paper_id])
        self.storage.execute(sql, tuple(params))

    def delete(self, paper_id: str) -> None:
        self.storage.execute("DELETE FROM translations WHERE paper_id = ?", (paper_id,))
        self.storage.execute("DELETE FROM paper_analyses WHERE paper_id = ?", (paper_id,))
        self.storage.execute("DELETE FROM paper_collections WHERE paper_id = ?", (paper_id,))
        self.storage.execute("DELETE FROM notes WHERE paper_id = ?", (paper_id,))
        self.storage.execute("DELETE FROM highlights WHERE paper_id = ?", (paper_id,))
        self.storage.execute("DELETE FROM reading_progress WHERE paper_id = ?", (paper_id,))
        self.storage.execute("DELETE FROM papers WHERE id = ?", (paper_id,))

    def create_analysis(self, analysis: PaperAnalysis) -> str:
        aid = analysis.id or str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        self.storage.execute(
            "INSERT INTO paper_analyses (id, paper_id, summary, key_points, methodology, conclusion, related_works, quality_score, raw_analysis, model_used, innovation_points, relevance_analysis, reference_value, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (aid, analysis.paper_id, analysis.summary, json.dumps(analysis.key_points), analysis.methodology, analysis.conclusion, json.dumps(analysis.related_works), analysis.quality_score, json.dumps(analysis.raw_analysis), analysis.model_used, json.dumps(analysis.innovation_points), analysis.relevance_analysis, analysis.reference_value, now),
        )
        return aid

    def get_analysis(self, paper_id: str) -> PaperAnalysis | None:
        row = self.storage.fetchone("SELECT * FROM paper_analyses WHERE paper_id = ? ORDER BY created_at DESC LIMIT 1", (paper_id,))
        return PaperAnalysis.from_db_row(row) if row else None
