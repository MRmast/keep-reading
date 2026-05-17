"""ComparerAgent - 论文对比 Agent"""
from agents.base import AgentConfig, BaseAgent


class ComparerAgent(BaseAgent):
    """对比 Agent：对比多篇论文"""

    AGENT_TYPE = "comparer"
    DEFAULT_CAPABILITIES = ["db.query", "llm.call", "db.write"]

    def __init__(self, config: AgentConfig, kernel):
        super().__init__(config, kernel)

    async def run(self, paper_ids: list = None, **kwargs) -> dict:
        """执行对比任务"""
        paper_ids = paper_ids or []
        if len(paper_ids) < 2:
            return {"success": False, "message": "Need at least 2 papers to compare"}

        # 获取论文信息
        # 调用 LLM 生成对比分析
        return {
            "success": True,
            "data": {
                "papers": paper_ids,
                "comparison": "Comparison result placeholder",
            },
        }
