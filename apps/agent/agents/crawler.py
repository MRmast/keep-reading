"""CrawlerAgent - 论文抓取 Agent"""
from agents.base import AgentConfig, BaseAgent


class CrawlerAgent(BaseAgent):
    """抓取 Agent：从 arXiv 等源抓取论文

    不直接引用 Skill，通过 kernel.run_skill() 统一调用。
    """

    AGENT_TYPE = "crawler"
    DEFAULT_CAPABILITIES = ["net.http", "file.write", "db.write"]
    AVAILABLE_SKILLS = ["arxiv_crawl"]

    def __init__(self, config: AgentConfig, kernel):
        super().__init__(config, kernel)

    async def run(self, source: str = "arxiv", categories: list = None, query: str = "", limit: int = 10, **kwargs) -> dict:
        """执行抓取任务 — 通过 Skill 名称统一调用"""
        if source == "arxiv":
            result = await self.kernel.run_skill(
                "arxiv_crawl",
                categories=categories or ["cs.AI"],
                query=query,
                limit=limit,
            )
            return result
        return {"success": False, "message": f"Unknown source: {source}"}
