"""Paper models"""
import json
from dataclasses import dataclass, field


@dataclass
class Paper:
    id: str = ""
    source: str = ""
    source_id: str = ""
    title: str = ""
    authors: list[str] = field(default_factory=list)
    abstract: str = ""
    published_at: str = ""
    pdf_url: str = ""
    source_url: str = ""
    categories: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    local_pdf_path: str = ""
    status: str = "pending"
    topics: list[str] = field(default_factory=list)
    innovation_score: float = 0.0
    relevance_score: float = 0.0
    user_direction: str = ""
    created_at: str = ""
    updated_at: str = ""

    @classmethod
    def from_db_row(cls, row: dict):
        def parse_json(text):
            try:
                return json.loads(text) if text else []
            except:
                return []
        def parse_dict(text):
            try:
                return json.loads(text) if text else {}
            except:
                return {}
        return cls(
            id=row.get("id", ""), source=row.get("source", ""), source_id=row.get("source_id", ""),
            title=row.get("title", ""), authors=parse_json(row.get("authors")),
            abstract=row.get("abstract", ""), published_at=row.get("published_at", ""),
            pdf_url=row.get("pdf_url", ""), source_url=row.get("source_url", ""),
            categories=parse_json(row.get("categories")), tags=parse_json(row.get("tags")),
            metadata=parse_dict(row.get("metadata")), local_pdf_path=row.get("local_pdf_path", ""),
            status=row.get("status", "pending"), topics=parse_json(row.get("topics")),
            innovation_score=row.get("innovation_score", 0.0) or 0.0,
            relevance_score=row.get("relevance_score", 0.0) or 0.0,
            user_direction=row.get("user_direction", ""),
            created_at=row.get("created_at", ""),
            updated_at=row.get("updated_at", ""),
        )

    def to_dict(self):
        return {
            "id": self.id, "source": self.source, "sourceId": self.source_id,
            "title": self.title, "authors": self.authors, "abstract": self.abstract,
            "publishedAt": self.published_at, "pdfUrl": self.pdf_url,
            "sourceUrl": self.source_url, "categories": self.categories,
            "tags": self.tags, "localPdfPath": self.local_pdf_path,
            "status": self.status, "topics": self.topics,
            "innovationScore": self.innovation_score,
            "relevanceScore": self.relevance_score,
            "userDirection": self.user_direction,
            "createdAt": self.created_at,
            "updatedAt": self.updated_at,
        }


@dataclass
class PaperAnalysis:
    id: str = ""
    paper_id: str = ""
    summary: str = ""
    key_points: list[str] = field(default_factory=list)
    methodology: str = ""
    conclusion: str = ""
    related_works: list[str] = field(default_factory=list)
    quality_score: float = 0.0
    raw_analysis: dict = field(default_factory=dict)
    model_used: str = ""
    innovation_points: list[str] = field(default_factory=list)
    relevance_analysis: str = ""
    reference_value: str = ""
    created_at: str = ""

    @classmethod
    def from_db_row(cls, row: dict):
        def parse_json(text):
            try:
                return json.loads(text) if text else []
            except:
                return []
        def parse_dict(text):
            try:
                return json.loads(text) if text else {}
            except:
                return {}
        return cls(
            id=row.get("id", ""), paper_id=row.get("paper_id", ""),
            summary=row.get("summary", ""), key_points=parse_json(row.get("key_points")),
            methodology=row.get("methodology", ""), conclusion=row.get("conclusion", ""),
            related_works=parse_json(row.get("related_works")),
            quality_score=row.get("quality_score", 0.0) or 0.0,
            raw_analysis=parse_dict(row.get("raw_analysis")),
            model_used=row.get("model_used", ""),
            innovation_points=parse_json(row.get("innovation_points")),
            relevance_analysis=row.get("relevance_analysis", ""),
            reference_value=row.get("reference_value", ""),
            created_at=row.get("created_at", ""),
        )

    def to_dict(self):
        return {
            "summary": self.summary, "keyPoints": self.key_points,
            "methodology": self.methodology, "conclusion": self.conclusion,
            "relatedWorks": self.related_works, "qualityScore": self.quality_score,
            "modelUsed": self.model_used,
            "innovationPoints": self.innovation_points,
            "relevanceAnalysis": self.relevance_analysis,
            "referenceValue": self.reference_value,
        }
