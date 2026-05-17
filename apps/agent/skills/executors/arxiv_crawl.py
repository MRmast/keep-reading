"""arXiv Crawl Skill Executor"""
import os
import urllib.parse
import xml.etree.ElementTree as ET

from agent_framework.skill_registry import SkillResult
from core.http_client import ManualHTTPClient
from infrastructure.logging import get_logger

_logger = get_logger(__name__)


async def execute(kernel, context, categories=None, query="", limit=10, **kwargs):
    """Crawl arXiv papers by category or query, download PDFs, return metadata."""
    try:
        client = ManualHTTPClient()
        cat_query = " OR ".join(f"cat:{c}" for c in (categories or ["cs.AI"]))
        search = f"({cat_query})" + (f" AND ({query})" if query else "")
        url = (
            f"http://export.arxiv.org/api/query?search_query={urllib.parse.quote(search)}"
            f"&max_results={limit}&sortBy=submittedDate"
        )
        r = await client.get(url)
        papers = _parse(r.text)

        for p in papers:
            if p.get("pdf_url"):
                pdf_path = os.path.join("papers", f"{p['source_id']}.pdf")
                try:
                    await client.download(p["pdf_url"], pdf_path)
                    p["local_pdf_path"] = pdf_path
                except Exception as e:
                    _logger.warning("Download failed: %s", e)

        return SkillResult(success=True, data={"papers": papers, "total": len(papers)})
    except Exception as e:
        return SkillResult(success=False, message=str(e))


def _parse(xml_text):
    """Parse arXiv Atom XML feed into paper metadata list."""
    papers = []
    try:
        root = ET.fromstring(xml_text.encode("utf-8"))
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        for entry in root.findall("atom:entry", ns):
            id_elem = entry.find("atom:id", ns)
            if id_elem is None:
                continue
            arxiv_id = id_elem.text.split("/")[-1].split("v")[0]
            title = entry.find("atom:title", ns).text.strip() if entry.find("atom:title", ns) else ""
            summary = entry.find("atom:summary", ns).text.strip() if entry.find("atom:summary", ns) else ""
            authors = [
                a.find("atom:name", ns).text
                for a in entry.findall("atom:author", ns)
                if a.find("atom:name", ns)
            ]
            cats = [c.get("term") for c in entry.findall("atom:category", ns) if c.get("term")]
            published = entry.find("atom:published", ns).text if entry.find("atom:published", ns) else ""
            papers.append({
                "source": "arxiv",
                "source_id": arxiv_id,
                "title": title,
                "authors": authors,
                "abstract": summary,
                "published_at": published,
                "pdf_url": f"https://arxiv.org/pdf/{arxiv_id}.pdf",
                "source_url": f"https://arxiv.org/abs/{arxiv_id}",
                "categories": cats,
                "tags": [],
            })
    except Exception as e:
        _logger.warning("Parse error: %s", e)
    return papers
