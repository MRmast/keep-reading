"""Translate Skill Executor"""
import re

from agent_framework.skill_registry import SkillResult
from tools.pdf_parser import PDFParserTool
from infrastructure.logging import get_logger

_logger = get_logger(__name__)


async def execute(kernel, context, paper_id: str = "", sections=None, **kwargs):
    """Translate an academic paper into Chinese, paragraph by paragraph."""
    try:
        paper_repo = context.get("paper_repo")
        if not paper_repo:
            return SkillResult(success=False, message="paper_repo not available in context")

        paper = paper_repo.get_by_id(paper_id)
        if not paper:
            return SkillResult(success=False, message="Paper not found")

        text = ""
        if paper.local_pdf_path:
            result = await PDFParserTool().execute(path=paper.local_pdf_path)
            text = result.data.get("text", "") if result.success else paper.abstract
        else:
            text = paper.abstract

        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        translations = []
        for i, para in enumerate(paragraphs):
            if len(para) < 10:
                translations.append({"index": i, "original": para, "translated": para})
                continue
            messages = [
                {"role": "system", "content": "You are a professional academic translator. Translate English to Chinese."},
                {"role": "user", "content": f"Translate:\n{para}"},
            ]
            translated = await kernel.complete_chat(messages, temperature=0.3)
            translations.append({"index": i, "original": para, "translated": translated.strip()})

        return SkillResult(success=True, data={"paper_id": paper_id, "translations": translations})
    except Exception as e:
        return SkillResult(success=False, message=str(e))
