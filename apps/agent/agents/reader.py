"""ReaderAgent - 论文阅读辅助 Agent"""
from agents.base import AgentConfig, BaseAgent


class ReaderAgent(BaseAgent):
    """阅读 Agent：提供阅读辅助功能"""

    AGENT_TYPE = "reader"
    DEFAULT_CAPABILITIES = ["file.read", "db.query", "db.write"]

    def __init__(self, config: AgentConfig, kernel):
        super().__init__(config, kernel)

    async def run(self, action: str = "get_progress", paper_id: str = "", **kwargs) -> dict:
        """执行阅读任务"""
        if action == "get_progress":
            # 获取阅读进度
            return {"success": True, "data": {"paper_id": paper_id, "progress": 0}}
        elif action == "save_progress":
            # 保存阅读进度
            progress = kwargs.get("progress", 0)
            return {"success": True, "data": {"paper_id": paper_id, "progress": progress}}
        return {"success": False, "message": f"Unknown action: {action}"}
