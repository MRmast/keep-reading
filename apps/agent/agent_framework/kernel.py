"""Agent 运行时内核"""
from application.ports.infrastructure import ILLMClient, IMemoryManager
from agent_framework.skill_registry import SkillRegistry
from agent_framework.tool import ToolExecutor, ToolRegistry


class AgentKernel:
    """Agent 运行时内核：协调所有组件

    对外通过 facade 方法暴露功能，禁止外部直接访问内部属性。
    """

    def __init__(
        self,
        llm_client: ILLMClient,
        tool_registry: ToolRegistry,
        skill_registry: SkillRegistry,
        memory_manager: IMemoryManager,
        tool_executor: ToolExecutor,
    ):
        self._llm = llm_client
        self._tools = tool_registry
        self._skills = skill_registry
        self._memory = memory_manager
        self._executor = tool_executor

    # --- LLM Facade ---

    async def complete_chat(self, messages: list[dict], **kwargs) -> str:
        """调用 LLM 完成对话"""
        return await self._llm.complete(messages, **kwargs)

    # --- Skill Facade ---

    async def run_skill(self, skill_name: str, **params) -> dict:
        """执行指定技能"""
        result = await self._skills.execute(skill_name, self, **params)
        return {"success": result.success, "data": result.data, "message": result.message}

    # --- Memory Facade ---

    def search_rag(self, query: str, top_k: int = 5) -> list[dict]:
        """RAG 检索相关论文"""
        return self._memory.search_rag(query, top_k)

    def add_paper_to_rag(self, paper_id: str, title: str, abstract: str, text: str, **kwargs) -> None:
        """添加论文到 RAG 知识库"""
        self._memory.add_paper_to_rag(paper_id, title, abstract, text, **kwargs)

    def add_chat_message(self, role: str, content: str, metadata: dict = None) -> None:
        """添加对话消息到短时记忆"""
        self._memory.add_message(role, content, metadata or {})

    def get_chat_context(self, max_entries: int = None) -> list[dict]:
        """获取对话上下文"""
        return self._memory.get_context(max_entries)

    def clear_chat_session(self) -> None:
        """清空当前对话会话"""
        self._memory.clear_session()

    async def compress_memory(self) -> None:
        """触发记忆压缩"""
        await self._memory.compress()

    def get_memory_stats(self) -> dict:
        """获取记忆系统统计"""
        return self._memory.get_stats()

    def save_long_term_memory(self, title: str, content: str, memory_type: str, tags: list, metadata: dict = None) -> str:
        """保存到长期记忆"""
        return self._memory.save_long_term(title, content, memory_type, tags, metadata or {})

    def search_long_term_by_type(self, memory_type: str) -> list[dict]:
        """按类型搜索长期记忆"""
        return self._memory.search_long_term_by_type(memory_type)

    def load_long_term_document(self, doc_id: str):
        """加载长期记忆文档"""
        return self._memory.load_long_term_document(doc_id)

    # --- Direct Task Execution ---

    async def run(self, task: str, system_prompt: str = "", model_type: str = "flash") -> str:
        """运行 Agent 完成指定任务（供 Agent 内部使用）"""
        self._memory.clear_session()
        if system_prompt:
            self._memory.add_system_message(system_prompt)
        self._memory.add_user_message(task)
        messages = self._memory.get_llm_context()
        response = await self._llm.complete(messages, temperature=0.3, model_type=model_type)
        return response

    # --- Internal Access (for agents/skills only) ---

    @property
    def llm(self):
        return self._llm

    @property
    def tools(self):
        return self._tools

    @property
    def skills(self):
        return self._skills

    @property
    def memory(self):
        return self._memory

    @property
    def executor(self):
        return self._executor
