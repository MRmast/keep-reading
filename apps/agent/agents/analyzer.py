"""AnalyzerAgent - 论文分析 Agent"""
from agents.base import AgentConfig, BaseAgent


class AnalyzerAgent(BaseAgent):
    """分析 Agent：使用 LLM 分析论文

    不直接引用 Skill，通过 kernel.run_skill() 统一调用。
    """

    AGENT_TYPE = "analyzer"
    DEFAULT_CAPABILITIES = ["file.read", "llm.call", "db.query", "db.write"]
    AVAILABLE_SKILLS = ["paper_analyze"]

    def __init__(self, config: AgentConfig, kernel):
        super().__init__(config, kernel)

    async def run(self, paper_id: str = "", text: str = "", **kwargs) -> dict:
        """执行分析任务 — 通过 Skill 名称统一调用"""
        return await self.kernel.run_skill(
            "paper_analyze",
            paper_id=paper_id,
            text=text,
            user_direction=kwargs.get("user_direction", ""),
        )
