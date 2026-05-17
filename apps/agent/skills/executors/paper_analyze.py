"""Paper Analyze Skill Executor"""
import json

from agent_framework.skill_registry import SkillResult
from models.paper import PaperAnalysis
from tools.pdf_parser import PDFParserTool
from infrastructure.logging import get_logger

_logger = get_logger(__name__)

ANALYSIS_PROMPT = """You are an expert academic paper analyst. Analyze the following paper thoroughly.

Title: {title}
Authors: {authors}
Abstract: {abstract}

Text Content:
{text}

User's Research Direction: {user_direction}

Please return a JSON object with the following structure:
{{
  "topics": ["topic1", "topic2"],
  "tags": ["tag1", "tag2", "tag3"],
  "summary": "Concise summary of the paper in 200-300 words",
  "key_points": ["key point 1", "key point 2", "key point 3"],
  "methodology": "Description of the methodology used",
  "conclusion": "Main conclusions and findings",
  "innovation_score": 8.5,
  "innovation_points": ["Innovation point 1", "Innovation point 2"],
  "relevance_score": 7.0,
  "relevance_analysis": "Detailed analysis of how this paper relates to the user's research direction, including specific connections and potential applications",
  "reference_value": "Assessment of whether and how this paper can be referenced or built upon in the user's work. Include specific ideas for adaptation.",
  "quality_score": 8.0,
  "related_works": ["Related work 1", "Related work 2"],
  "model_used": "gpt-4o-mini"
}}

Scoring guidelines:
- innovation_score: 1-10, higher means more novel and groundbreaking
- relevance_score: 1-10, higher means more relevant to user's research direction
- quality_score: 1-10, overall academic quality

Be specific, objective, and constructive in your analysis."""


async def execute(kernel, context, paper_id: str = "", text: str = "", user_direction: str = "", **kwargs):
    """Deeply analyze an academic paper using LLM."""
    try:
        paper_repo = context.get("paper_repo")
        if not paper_repo:
            return SkillResult(success=False, message="paper_repo not available in context")

        paper = paper_repo.get_by_id(paper_id)
        if not paper:
            return SkillResult(success=False, message="Paper not found")

        paper_text = ""
        if paper.local_pdf_path:
            result = await PDFParserTool().execute(path=paper.local_pdf_path)
            paper_text = result.data.get("text", "") if result.success else paper.abstract
        else:
            paper_text = paper.abstract

        if not user_direction:
            user_direction = "General academic research in computer science and artificial intelligence"

        prompt = ANALYSIS_PROMPT.format(
            title=paper.title,
            authors=paper.authors,
            abstract=paper.abstract,
            text=paper_text[:20000],
            user_direction=user_direction,
        )

        messages = [
            {"role": "system", "content": "You are an expert academic paper analyzer."},
            {"role": "user", "content": prompt},
        ]
        response = await kernel.complete_chat(messages, temperature=0.3)

        cleaned = response.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        analysis = json.loads(cleaned.strip())

        paper_analysis = PaperAnalysis(
            paper_id=paper_id,
            summary=analysis.get("summary", ""),
            key_points=analysis.get("key_points", []),
            methodology=analysis.get("methodology", ""),
            conclusion=analysis.get("conclusion", ""),
            related_works=analysis.get("related_works", []),
            quality_score=analysis.get("quality_score", 0.0),
            raw_analysis=analysis,
            model_used=analysis.get("model_used", "gpt-4o-mini"),
            innovation_points=analysis.get("innovation_points", []),
            relevance_analysis=analysis.get("relevance_analysis", ""),
            reference_value=analysis.get("reference_value", ""),
        )
        paper_repo.create_analysis(paper_analysis)

        paper_repo.update_analysis_fields(
            paper_id=paper_id,
            topics=analysis.get("topics", []),
            innovation_score=analysis.get("innovation_score", 0.0),
            relevance_score=analysis.get("relevance_score", 0.0),
            user_direction=user_direction,
        )

        kernel.add_paper_to_rag(
            paper_id=paper_id,
            title=paper.title,
            abstract=paper.abstract,
            text=paper_text[:15000],
            topics=analysis.get("topics", []),
            tags=analysis.get("tags", []),
            key_points=analysis.get("key_points", []),
        )

        return SkillResult(success=True, data=analysis)
    except Exception as e:
        _logger.exception("Paper analyze failed: %s", e)
        return SkillResult(success=False, message=str(e))
