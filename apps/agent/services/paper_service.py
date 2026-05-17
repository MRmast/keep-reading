"""Paper Service"""
from models.paper import Paper, PaperAnalysis
from application.ports.repositories import IPaperRepository


class PaperService:
    def __init__(self, repo: IPaperRepository):
        self._repo = repo

    def list_papers(self, page=1, page_size=20, source=None, status=None, search=None):
        offset = (page - 1) * page_size
        papers, total = self._repo.list_all(offset, page_size, source, status, search)
        items = []
        for paper in papers:
            data = paper.to_dict()
            analysis = self._repo.get_analysis(paper.id)
            if analysis:
                data["analysis"] = analysis.to_dict()
            items.append(data)
        return {"items": items, "total": total, "page": page, "pageSize": page_size, "hasMore": offset + len(papers) < total}

    def get_paper(self, paper_id: str):
        paper = self._repo.get_by_id(paper_id)
        if not paper:
            return None
        data = paper.to_dict()
        analysis = self._repo.get_analysis(paper_id)
        if analysis:
            data["analysis"] = analysis.to_dict()
        return data

    def create_paper(self, data: dict):
        paper = Paper(source=data.get("source"), source_id=data.get("sourceId"), title=data.get("title", ""),
                      authors=data.get("authors", []), abstract=data.get("abstract", ""),
                      published_at=data.get("publishedAt"), pdf_url=data.get("pdfUrl"),
                      source_url=data.get("sourceUrl"), categories=data.get("categories", []),
                      tags=data.get("tags", []), metadata=data.get("metadata", {}),
                      local_pdf_path=data.get("localPdfPath"), status=data.get("status", "pending"))
        existing = self._repo.get_by_id(data.get("id", ""))
        if existing:
            return existing
        paper.id = self._repo.create(paper)
        return paper

    def delete_paper(self, paper_id: str):
        paper = self._repo.get_by_id(paper_id)
        if not paper:
            return False
        self._repo.delete(paper_id)
        return True
