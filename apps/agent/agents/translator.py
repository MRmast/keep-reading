"""TranslatorAgent - 论文翻译 Agent"""
from agents.base import AgentConfig, BaseAgent


class TranslatorAgent(BaseAgent):
    """翻译 Agent：将论文翻译为中文

    不直接引用 Skill，通过 kernel.run_skill() 统一调用。
    """

    AGENT_TYPE = "translator"
    DEFAULT_CAPABILITIES = ["file.read", "llm.call", "db.query", "db.write"]
    AVAILABLE_SKILLS = ["translate"]

    def __init__(self, config: AgentConfig, kernel):
        super().__init__(config, kernel)

    async def run(self, paper_id: str = "", sections: list = None, **kwargs) -> dict:
        """执行翻译任务 — 通过 Skill 名称统一调用"""
        return await self.kernel.run_skill(
            "translate",
            paper_id=paper_id,
            sections=sections,
        )
