"""Chat Service - 论文对话业务逻辑"""
import asyncio
import time

from application.ports.infrastructure import ILLMClient, IMemoryManager
from application.ports.repositories import IPaperRepository
from domain.exceptions import EntityNotFoundError, ValidationError
from infrastructure.logging import get_logger


class ChatService:
    """论文对话服务：处理与论文的 LLM 对话"""

    def __init__(
        self,
        paper_repository: IPaperRepository,
        memory_manager: IMemoryManager,
        llm_client: ILLMClient,
    ):
        self._paper_repo = paper_repository
        self._memory = memory_manager
        self._llm = llm_client
        self._logger = get_logger(__name__)

    async def chat_about_paper(self, paper_id: str, user_id: str, message: str) -> dict:
        if not paper_id or not message:
            raise ValidationError("paperId and message are required")

        paper = self._paper_repo.get_by_id(paper_id)
        if not paper:
            raise EntityNotFoundError("Paper not found")

        analysis = self._paper_repo.get_analysis(paper_id)
        rag_results = self._memory.search_rag(message, top_k=3)

        rag_context = ""
        if rag_results:
            rag_context = "\n\nRelated papers from knowledge base:\n"
            for r in rag_results:
                if r.get("paper_id") != paper_id:
                    rag_context += f"- {r.get('title', '')}: {r.get('abstract', '')[:200]}...\n"

        paper_context = self._build_paper_context(paper, analysis)
        system_prompt = self._build_system_prompt(paper_context, rag_context)

        messages = [{"role": "system", "content": system_prompt}]
        context = self._memory.get_chat_context(max_entries=10)
        for entry in context:
            if entry.get("role") in ("user", "assistant"):
                messages.append({"role": entry["role"], "content": entry["content"]})
        messages.append({"role": "user", "content": message})

        response_text = await self._llm.complete(messages, temperature=0.4)

        session_key = f"chat_{paper_id}_{user_id}"
        self._memory.add_chat_message("user", message, {"paper_id": paper_id, "session": session_key})
        self._memory.add_chat_message("assistant", response_text, {"paper_id": paper_id, "session": session_key})

        # Check if memory compression needed
        if self._memory.short_term.is_full(round_threshold=10):
            asyncio.create_task(self._memory.compress())

        return {
            "paperId": paper_id,
            "message": message,
            "response": response_text,
            "ragSources": [{"id": r.get("paper_id"), "title": r.get("title"), "score": r.get("score")} for r in rag_results],
        }

    def get_chat_history(self, paper_id: str, user_id: str) -> list[dict]:
        context = self._memory.get_chat_context()
        filtered = [
            {"role": c["role"], "content": c["content"], "timestamp": c.get("timestamp", 0)}
            for c in context
            if c.get("metadata", {}).get("paper_id") == paper_id or not paper_id
        ]
        return filtered

    def clear_chat_history(self) -> None:
        self._memory.clear_chat_session()

    def set_user_direction(self, direction: str) -> None:
        self._memory.save_long_term(
            title="User Research Direction",
            content=f"""<p><strong>Research Direction:</strong> {direction}</p>
            <p>This defines the user's primary research interests.</p>""",
            memory_type="user_config",
            tags=["user_direction", "config"],
            metadata={"direction": direction},
        )

    def get_user_direction(self) -> str:
        memories = self._memory.search_long_term_by_type("user_config")
        for mem in memories:
            doc = self._memory.load_long_term_document(mem.get("id", ""))
            if doc and "User Research Direction" in getattr(doc, "title", ""):
                return getattr(doc, "metadata", {}).get("direction", "")
        return ""

    def _build_paper_context(self, paper, analysis) -> str:
        ctx = f"""Title: {getattr(paper, 'title', '')}
Authors: {', '.join(getattr(paper, 'authors', []))}
Topics: {', '.join(getattr(paper, 'topics', []))}
Tags: {', '.join(getattr(paper, 'tags', []))}
Innovation Score: {getattr(paper, 'innovation_score', 0)}/10
Relevance Score: {getattr(paper, 'relevance_score', 0)}/10

Abstract:
{getattr(paper, 'abstract', '')}
"""
        if analysis:
            ctx += f"""
Analysis Summary:
{getattr(analysis, 'summary', '')}

Key Points:
{chr(10).join('- ' + kp for kp in getattr(analysis, 'key_points', []))}

Innovation Points:
{chr(10).join('- ' + ip for ip in getattr(analysis, 'innovation_points', []))}

Relevance Analysis:
{getattr(analysis, 'relevance_analysis', '')}

Reference Value:
{getattr(analysis, 'reference_value', '')}

Methodology:
{getattr(analysis, 'methodology', '')}

Conclusion:
{getattr(analysis, 'conclusion', '')}
"""
        return ctx

    def _build_system_prompt(self, paper_context: str, rag_context: str) -> str:
        return f"""You are an expert academic research assistant.

{paper_context}
{rag_context}

Guidelines:
- Answer based specifically on the paper content provided above
- Be precise and cite specific sections or findings when possible
- If the user asks about something not in the paper, say so clearly
- Help the user understand complex concepts in accessible terms
- Suggest connections to related work when relevant"""
