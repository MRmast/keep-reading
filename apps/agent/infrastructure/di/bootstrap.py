"""Composition Root - 唯一允许实例化具体类的地方

所有依赖在此组装，通过构造函数注入到各层。
禁止在业务代码中直接 new 具体类。
"""
from core.config import Config
from core.container import Container
from core.http_server import HTTPServer
from core.llm_client import LLMClientFactory
from core.middleware import cors_middleware, error_middleware, logging_middleware
from core.scheduler import Scheduler
from core.storage import Storage

from agent_framework.kernel import AgentKernel
from agent_framework.skill_registry import SkillRegistry
from agent_framework.tool import ToolExecutor, ToolRegistry
from agent_framework.memory import MemoryManager
from core.memory.short_term import ShortTermMemory
from core.memory.long_term import LongTermMemory
from core.memory.rag_memory import RAGMemory
from core.memory.compression import MemoryCompressor

from bus.bus import AgentBus

from harness.harness import AgentHarness
from harness.orchestrator import AgentOrchestrator
from harness.worker_pool import WorkerPool

from tools.file_system import FileSystemTool
from tools.http_client import HttpClientTool
from tools.pdf_parser import PDFParserTool
from tools.web_search import WebSearchTool

from repositories.paper_repo import PaperRepository
from repositories.collection_repo import CollectionRepository
from repositories.note_repo import NoteRepository
from repositories.highlight_repo import HighlightRepository
from repositories.reading_progress_repo import ReadingProgressRepository
from repositories.task_repo import TaskRepository
from repositories.trace_repo import TraceRepository

from services.paper_service import PaperService
from services.collection_service import CollectionService
from services.note_service import NoteService
from services.highlight_service import HighlightService
from services.reading_progress_service import ReadingProgressService
from services.task_service import TaskService

from application.services.chat_service import ChatService
from application.services.memory_service import MemoryService
from application.services.agent_service import AgentService
from application.services.trace_service import TraceService
from application.services.scheduler_service import SchedulerService
from application.services.orchestrator_service import WorkflowPostProcessor

from infrastructure.logging import setup_logging, get_logger

import handlers.paper_handler as paper_handler_module
import handlers.collection_handler as collection_handler_module
import handlers.note_handler as note_handler_module
import handlers.highlight_handler as highlight_handler_module
import handlers.crawl_handler as crawl_handler_module
import handlers.task_handler as task_handler_module
import handlers.agent_handler as agent_handler_module
import handlers.reading_progress_handler as reading_progress_handler_module
import handlers.chat_handler as chat_handler_module
import handlers.memory_handler as memory_handler_module
import handlers.scheduler_handler as scheduler_handler_module
import handlers.trace_handler as trace_handler_module


class Bootstrap:
    """组合根：组装整个应用的所有依赖"""

    def __init__(self):
        self.container = Container()
        self.config: Config | None = None
        self.server: HTTPServer | None = None
        self.storage: Storage | None = None
        self.bus: AgentBus | None = None
        self.harness: AgentHarness | None = None
        self.scheduler: Scheduler | None = None
        self.kernel: AgentKernel | None = None
        self._logger = get_logger(__name__)

    def run(self) -> HTTPServer:
        setup_logging()
        self.config = Config.from_env()
        self._build_infrastructure()
        self._build_repositories()
        self._build_domain_services()
        self._build_application_services()
        self._build_handlers()
        self._register_agent_factories()
        self._register_scheduler_handlers()
        self._setup_routes()
        self._init_schema()
        self._setup_default_tasks()
        return self.server

    def _build_infrastructure(self) -> None:
        # Storage
        self.storage = Storage("data/keep_reading.db")
        self.container.register_singleton("storage", self.storage)

        # LLM
        llm = LLMClientFactory.create_routing_client(self.config)
        self.container.register_singleton("llm", llm)

        # Tools
        tool_registry = ToolRegistry()
        tool_registry.register(FileSystemTool())
        tool_registry.register(HttpClientTool())
        tool_registry.register(PDFParserTool())
        tool_registry.register(WebSearchTool())
        self.container.register_singleton("tool_registry", tool_registry)

        # Skills — discover .md files (front matter only, progressive disclosure)
        skill_registry = SkillRegistry()
        skill_registry.discover("skills")
        self.container.register_singleton("skill_registry", skill_registry)

        # Memory
        short_term = ShortTermMemory(max_entries=50)
        long_term = LongTermMemory(storage_dir=f"{self.config.agent_storage_dir}/long_term")
        rag = RAGMemory(storage_dir=f"{self.config.agent_storage_dir}/rag")
        compressor = MemoryCompressor()
        memory_manager = MemoryManager(short_term, long_term, rag, compressor)
        self.container.register_singleton("memory_manager", memory_manager)

        # Tool Executor
        tool_executor = ToolExecutor(tool_registry)
        self.container.register_singleton("tool_executor", tool_executor)

        # Kernel
        self.kernel = AgentKernel(
            llm_client=llm,
            tool_registry=tool_registry,
            skill_registry=skill_registry,
            memory_manager=memory_manager,
            tool_executor=tool_executor,
        )
        self.container.register_singleton("kernel", self.kernel)

        # Bus
        self.bus = AgentBus()
        self.container.register_singleton("bus", self.bus)

        # Harness
        trace_repo = TraceRepository(self.storage)
        worker_pool = WorkerPool(max_workers=self.config.max_workers)
        self.harness = AgentHarness(
            worker_pool=worker_pool,
            max_workers=self.config.max_workers,
            trace_repository=trace_repo,
        )
        self.container.register_singleton("harness", self.harness)

        # Scheduler
        self.scheduler = Scheduler(self.storage)
        self.container.register_singleton("scheduler", self.scheduler)

    def _build_repositories(self) -> None:
        self.container.register_singleton("paper_repo", PaperRepository(self.storage))
        self.container.register_singleton("collection_repo", CollectionRepository(self.storage))
        self.container.register_singleton("note_repo", NoteRepository(self.storage))
        self.container.register_singleton("highlight_repo", HighlightRepository(self.storage))
        self.container.register_singleton("reading_progress_repo", ReadingProgressRepository(self.storage))
        self.container.register_singleton("task_repo", TaskRepository(self.storage))
        self.container.register_singleton("trace_repo", TraceRepository(self.storage))

        # Inject repositories into SkillRegistry context for skill executors
        skill_registry = self.container.resolve("skill_registry")
        skill_registry.set_context({"paper_repo": self.container.resolve("paper_repo")})

    def _build_domain_services(self) -> None:
        self.container.register_singleton("paper_service", PaperService(self.container.resolve("paper_repo")))
        self.container.register_singleton("collection_service", CollectionService(self.container.resolve("collection_repo")))
        self.container.register_singleton("note_service", NoteService(self.container.resolve("note_repo")))
        self.container.register_singleton("highlight_service", HighlightService(self.container.resolve("highlight_repo")))
        self.container.register_singleton("reading_progress_service", ReadingProgressService(self.container.resolve("reading_progress_repo")))
        self.container.register_singleton("task_service", TaskService(self.container.resolve("task_repo")))

    def _build_application_services(self) -> None:
        self.container.register_singleton("chat_service", ChatService(
            paper_repository=self.container.resolve("paper_repo"),
            memory_manager=self.container.resolve("memory_manager"),
            llm_client=self.container.resolve("llm"),
        ))
        self.container.register_singleton("memory_service", MemoryService(
            memory_manager=self.container.resolve("memory_manager"),
        ))
        self.container.register_singleton("agent_service", AgentService(
            harness=self.container.resolve("harness"),
            event_bus=self.container.resolve("bus"),
        ))
        self.container.register_singleton("trace_service", TraceService(
            trace_repository=self.container.resolve("trace_repo"),
        ))
        self.container.register_singleton("scheduler_service", SchedulerService(
            scheduler=self.container.resolve("scheduler"),
        ))

    def _build_handlers(self) -> None:
        self.handlers = {}
        self.handlers.update(paper_handler_module.make_handlers(
            paper_service=self.container.resolve("paper_service"),
            agent_service=self.container.resolve("agent_service"),
        ))
        self.handlers.update(collection_handler_module.make_handlers(
            collection_service=self.container.resolve("collection_service"),
        ))
        self.handlers.update(note_handler_module.make_handlers(
            note_service=self.container.resolve("note_service"),
        ))
        self.handlers.update(highlight_handler_module.make_handlers(
            highlight_service=self.container.resolve("highlight_service"),
        ))
        self.handlers.update(crawl_handler_module.make_handlers(
            agent_service=self.container.resolve("agent_service"),
        ))
        self.handlers.update(task_handler_module.make_handlers(
            task_service=self.container.resolve("task_service"),
        ))
        self.handlers.update(agent_handler_module.make_handlers(
            agent_service=self.container.resolve("agent_service"),
        ))
        self.handlers.update(reading_progress_handler_module.make_handlers(
            reading_progress_service=self.container.resolve("reading_progress_service"),
        ))
        self.handlers.update(chat_handler_module.make_handlers(
            chat_service=self.container.resolve("chat_service"),
        ))
        self.handlers.update(memory_handler_module.make_handlers(
            memory_service=self.container.resolve("memory_service"),
        ))
        self.handlers.update(scheduler_handler_module.make_handlers(
            scheduler_service=self.container.resolve("scheduler_service"),
        ))
        self.handlers.update(trace_handler_module.make_handlers(
            trace_service=self.container.resolve("trace_service"),
        ))

    def _register_agent_factories(self) -> None:
        kernel = self.container.resolve("kernel")
        harness = self.harness

        def crawler_factory(instance):
            from agents.crawler import CrawlerAgent, AgentConfig
            config = AgentConfig(**instance.config)
            agent = CrawlerAgent(config, kernel)
            instance.metadata["agent"] = agent
            return agent.get_capabilities()

        def analyzer_factory(instance):
            from agents.analyzer import AnalyzerAgent, AgentConfig
            config = AgentConfig(**instance.config)
            agent = AnalyzerAgent(config, kernel)
            instance.metadata["agent"] = agent
            return agent.get_capabilities()

        def translator_factory(instance):
            from agents.translator import TranslatorAgent, AgentConfig
            config = AgentConfig(**instance.config)
            agent = TranslatorAgent(config, kernel)
            instance.metadata["agent"] = agent
            return agent.get_capabilities()

        def reader_factory(instance):
            from agents.reader import ReaderAgent, AgentConfig
            config = AgentConfig(**instance.config)
            agent = ReaderAgent(config, kernel)
            instance.metadata["agent"] = agent
            return agent.get_capabilities()

        def note_taker_factory(instance):
            from agents.note_taker import NoteTakerAgent, AgentConfig
            config = AgentConfig(**instance.config)
            agent = NoteTakerAgent(config, kernel)
            instance.metadata["agent"] = agent
            return agent.get_capabilities()

        def comparer_factory(instance):
            from agents.comparer import ComparerAgent, AgentConfig
            config = AgentConfig(**instance.config)
            agent = ComparerAgent(config, kernel)
            instance.metadata["agent"] = agent
            return agent.get_capabilities()

        def recommender_factory(instance):
            from agents.recommender import RecommenderAgent, AgentConfig
            config = AgentConfig(**instance.config)
            agent = RecommenderAgent(config, kernel)
            instance.metadata["agent"] = agent
            return agent.get_capabilities()

        def citation_factory(instance):
            from agents.citation import CitationAgent, AgentConfig
            config = AgentConfig(**instance.config)
            agent = CitationAgent(config, kernel)
            instance.metadata["agent"] = agent
            return agent.get_capabilities()

        def reviewer_factory(instance):
            from agents.reviewer import ReviewerAgent, AgentConfig
            config = AgentConfig(**instance.config)
            agent = ReviewerAgent(config, kernel)
            instance.metadata["agent"] = agent
            return agent.get_capabilities()

        def failure_handler_factory(instance):
            from agents.failure_handler import FailureHandlerAgent, AgentConfig
            config = AgentConfig(**instance.config)
            agent = FailureHandlerAgent(config, kernel)
            instance.metadata["agent"] = agent
            return agent.get_capabilities()

        harness.register_factory("crawler", crawler_factory)
        harness.register_factory("analyzer", analyzer_factory)
        harness.register_factory("translator", translator_factory)
        harness.register_factory("reader", reader_factory)
        harness.register_factory("note_taker", note_taker_factory)
        harness.register_factory("comparer", comparer_factory)
        harness.register_factory("recommender", recommender_factory)
        harness.register_factory("citation", citation_factory)
        harness.register_factory("reviewer", reviewer_factory)
        harness.register_factory("failure_handler", failure_handler_factory)

        # Orchestrator post-processor
        trace_repo = TraceRepository(self.storage)
        post_processor = WorkflowPostProcessor(
            harness=harness,
            trace_repository=trace_repo,
        )
        orchestrator = AgentOrchestrator(harness, post_processor)
        self.container.register_singleton("orchestrator", orchestrator)

    def _register_scheduler_handlers(self) -> None:
        scheduler = self.scheduler
        kernel = self.kernel
        bus = self.bus
        harness = self.harness

        async def handle_agent_task(payload: dict):
            agent_type = payload.get("agent_type", "")
            params = payload.get("params", {})
            instance = await harness.spawn(agent_type, params)
            agent = instance.metadata.get("agent")
            if agent:
                result = await harness.execute(instance.id, agent.run, **params)
            await harness.kill(instance.id)
            return result

        async def handle_bus_event(payload: dict):
            event_type = payload.get("event_type", "scheduler.tick")
            data = payload.get("data", {})
            await bus.publish({
                "type": event_type,
                "source": "scheduler",
                "data": data,
            })

        async def handle_skill_task(payload: dict):
            skill_name = payload.get("skill", "")
            params = payload.get("params", {})
            return await kernel.run_skill(skill_name, **params)

        async def handle_memory_compress(payload: dict):
            await kernel.compress_memory()
            compressor = MemoryCompressor()
            archived = compressor.compress_long_term(kernel.memory.long_term)
            return {"archived": archived}

        scheduler.register_handler("agent", handle_agent_task)
        scheduler.register_handler("bus_event", handle_bus_event)
        scheduler.register_handler("skill", handle_skill_task)
        scheduler.register_handler("memory_compress", handle_memory_compress)

    def _setup_routes(self) -> None:
        self.server = HTTPServer(host=self.config.host, port=self.config.port)
        self.server.use_multiple(
            error_middleware(),
            logging_middleware(),
            cors_middleware(),
        )
        h = self.handlers

        # Papers
        self.server.get("/api/papers", h["list_papers"])
        self.server.get("/api/papers/{id}", h["get_paper"])
        self.server.post("/api/papers", h["create_paper"])
        self.server.delete("/api/papers/{id}", h["delete_paper"])
        self.server.post("/api/papers/{id}/analyze", h["analyze_paper"])
        self.server.post("/api/papers/{id}/translate", h["translate_paper"])

        # Collections
        self.server.get("/api/collections", h["list_collections"])
        self.server.get("/api/collections/{id}", h["get_collection"])
        self.server.post("/api/collections", h["create_collection"])
        self.server.put("/api/collections/{id}", h["update_collection"])
        self.server.delete("/api/collections/{id}", h["delete_collection"])
        self.server.post("/api/collections/{id}/papers", h["add_paper_to_collection"])
        self.server.delete("/api/collections/{id}/papers/{paperId}", h["remove_paper_from_collection"])

        # Notes
        self.server.get("/api/notes", h["list_notes"])
        self.server.post("/api/notes", h["create_note"])
        self.server.delete("/api/notes/{id}", h["delete_note"])

        # Highlights
        self.server.get("/api/highlights", h["list_highlights"])
        self.server.post("/api/highlights", h["create_highlight"])
        self.server.delete("/api/highlights/{id}", h["delete_highlight"])

        # Crawl / Compare / Recommend / Citation
        self.server.post("/api/crawl", h["crawl_papers"])
        self.server.post("/api/compare", h["compare_papers"])
        self.server.post("/api/recommend", h["recommend_papers"])
        self.server.get("/api/papers/{id}/citation", h["get_citation"])

        # Tasks
        self.server.get("/api/tasks", h["list_tasks"])
        self.server.get("/api/tasks/{id}", h["get_task"])
        self.server.post("/api/tasks", h["create_task"])
        self.server.delete("/api/tasks/{id}", h["delete_task"])

        # Agents
        self.server.get("/api/agents", h["list_agents"])
        self.server.get("/api/agents/{id}", h["get_agent"])
        self.server.delete("/api/agents/{id}", h["kill_agent"])
        self.server.post("/api/agents/{id}/pause", h["pause_agent"])
        self.server.post("/api/agents/{id}/resume", h["resume_agent"])
        self.server.get("/api/agents/stats", h["get_harness_stats"])

        # Reading Progress
        self.server.get("/api/reading-progress", h["get_progress"])
        self.server.post("/api/reading-progress", h["save_progress"])
        self.server.get("/api/reading-progress/list", h["list_progress"])

        # Chat
        self.server.post("/api/chat", h["chat_about_paper"])
        self.server.get("/api/chat/history", h["get_chat_history"])
        self.server.delete("/api/chat/history", h["clear_chat_history"])
        self.server.post("/api/user/direction", h["set_user_direction"])
        self.server.get("/api/user/direction", h["get_user_direction"])

        # Memory
        self.server.get("/api/memory/stats", h["get_memory_stats"])
        self.server.post("/api/memory/compress", h["compress_memory"])
        self.server.get("/api/memory/rag/search", h["search_rag"])
        self.server.get("/api/memory/long-term", h["get_long_term_memories"])

        # Scheduler
        self.server.get("/api/scheduler/tasks", h["list_scheduled_tasks"])
        self.server.get("/api/scheduler/tasks/{id}", h["get_scheduled_task"])
        self.server.post("/api/scheduler/tasks", h["create_scheduled_task"])
        self.server.delete("/api/scheduler/tasks/{id}", h["delete_scheduled_task"])
        self.server.post("/api/scheduler/tasks/{id}/pause", h["pause_scheduled_task"])
        self.server.post("/api/scheduler/tasks/{id}/resume", h["resume_scheduled_task"])
        self.server.post("/api/scheduler/tasks/{id}/trigger", h["trigger_scheduled_task"])
        self.server.get("/api/scheduler/stats", h["get_scheduler_stats"])

        # Traces
        self.server.get("/api/traces", h["list_traces"])
        self.server.get("/api/traces/{id}", h["get_trace"])

    def _init_schema(self) -> None:
        for migration in ["migrations/001_init.sql", "migrations/002_enhance_analysis.sql", "migrations/003_scheduler.sql", "migrations/004_trace.sql"]:
            self.storage.init_schema(migration)

    def _setup_default_tasks(self) -> None:
        import time
        existing = {t.name for t in self.scheduler.list_tasks()}

        if "memory_compress" not in existing:
            self.scheduler.create_task(
                name="memory_compress",
                task_type="memory_compress",
                schedule_type="interval",
                schedule_config={"interval": 300, "initial_delay": 60},
                payload={},
            )

        if "health_report" not in existing:
            self.scheduler.create_task(
                name="health_report",
                task_type="bus_event",
                schedule_type="interval",
                schedule_config={"interval": 300},
                payload={
                    "event_type": "system.health_check",
                    "data": {"timestamp": time.time()},
                },
            )
