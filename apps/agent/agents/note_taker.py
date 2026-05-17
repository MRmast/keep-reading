"""NoteTakerAgent - 笔记管理 Agent"""
from agents.base import AgentConfig, BaseAgent


class NoteTakerAgent(BaseAgent):
    """笔记 Agent：管理论文笔记"""

    AGENT_TYPE = "note_taker"
    DEFAULT_CAPABILITIES = ["db.query", "db.write", "llm.call"]

    def __init__(self, config: AgentConfig, kernel):
        super().__init__(config, kernel)

    async def run(self, action: str = "add", paper_id: str = "", content: str = "", **kwargs) -> dict:
        """执行笔记任务"""
        if action == "add":
            return {"success": True, "data": {"paper_id": paper_id, "note_id": "placeholder"}}
        elif action == "list":
            return {"success": True, "data": {"paper_id": paper_id, "notes": []}}
        elif action == "delete":
            note_id = kwargs.get("note_id", "")
            return {"success": True, "data": {"deleted": note_id}}
        return {"success": False, "message": f"Unknown action: {action}"}
