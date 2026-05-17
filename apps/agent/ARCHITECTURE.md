# Keep Reading Agent — 架构设计文档

## 1. 项目概述

Keep Reading Agent 是一个面向学术论文阅读场景的 AI Agent 系统。它支持论文爬取、分析、翻译、对比、收藏、笔记、阅读进度追踪，以及基于 RAG 的智能对话。

系统采用 **Clean Architecture / Ports & Adapters** 架构，核心目标是：**高内聚、低耦合、可测试、可扩展**。

---

## 2. 架构分层

```
┌─────────────────────────────────────────────────────────────────┐
│  interface/          HTTP 薄适配层（Handler）                      │
│  handlers/*.py        只负责：解析请求、调用 Service、返回 Response   │
├─────────────────────────────────────────────────────────────────┤
│  application/        应用层                                       │
│  services/*.py        业务逻辑（编排领域对象、调用端口）              │
│  ports/*.py           应用定义的接口（基础设施必须实现）              │
├─────────────────────────────────────────────────────────────────┤
│  domain/             领域层                                       │
│  exceptions.py        领域异常，零外部依赖                          │
├─────────────────────────────────────────────────────────────────┤
│  infrastructure/     基础设施层                                   │
│  di/bootstrap.py      组合根（唯一实例化具体类的地方）               │
│  logging.py           结构化日志                                   │
├─────────────────────────────────────────────────────────────────┤
│  core/               技术实现                                      │
│  llm_client.py        LLM 客户端（OpenAI 协议兼容）                 │
│  storage.py           SQLite 存储                                  │
│  http_server.py       手动 HTTP 服务器                             │
│  scheduler.py         定时任务调度器                               │
│  memory/              三层记忆系统                                  │
├─────────────────────────────────────────────────────────────────┤
│  agents/             各类 Agent 实现                               │
│  harness/            Agent 生命周期管理（状态机、线程池、轨迹记录）    │
│  bus/                事件总线                                      │
│  skills/             可复用技能                                    │
│  tools/              工具集                                        │
└─────────────────────────────────────────────────────────────────┘
```

**核心原则**：
- `domain/` 零外部依赖
- `application/` 只依赖 `domain/`
- `interface/` 只依赖 `application/`
- `infrastructure/` 实现 `application/ports/` 中定义的接口
- **依赖方向永远向内**，禁止跨层调用

---

## 3. 各层职责

### 3.1 domain/ — 纯领域

- `exceptions.py`: 定义领域异常体系（`DomainError`, `EntityNotFoundError`, `ValidationError` 等）
- 不包含任何框架、I/O、数据库依赖

### 3.2 application/ports/ — 应用端口

应用层声明"我需要什么能力"，基础设施负责实现。

**基础设施端口** (`infrastructure.py`):
- `ILLMClient`: LLM 调用能力
- `IStorage`: 数据持久化
- `IEventBus`: 事件发布订阅
- `IAgentHarness`: Agent 生命周期管理
- `IScheduler`: 定时任务调度
- `IMemoryManager`: 记忆系统管理
- `ILogger`: 结构化日志

**仓库端口** (`repositories.py`):
- `IPaperRepository`, `ICollectionRepository`, `INoteRepository`
- `IHighlightRepository`, `IReadingProgressRepository`
- `ITaskRepository`, `ITraceRepository`

### 3.3 application/services/ — 业务逻辑

所有业务逻辑集中在此，禁止 Handler 直接调用 Repository 或 Kernel 内部。

| 服务 | 职责 |
|------|------|
| `ChatService` | RAG 检索、Prompt 构建、LLM 调用、记忆保存、压缩检查 |
| `MemoryService` | 记忆统计、压缩触发、RAG 搜索、长期记忆查询 |
| `AgentService` | Agent 创建、执行、暂停、恢复、终止、统计 |
| `TraceService` | 执行轨迹记录查询 |
| `SchedulerService` | 定时任务 CRUD |
| `WorkflowPostProcessor` | Reviewer 审核、Failure Handler 诊断 |
| `PaperService` | 论文 CRUD、分析、状态管理 |
| `CollectionService` | 收藏夹 CRUD、论文关联 |
| `NoteService` | 笔记管理 |
| `HighlightService` | 高亮管理 |
| `ReadingProgressService` | 阅读进度管理 |
| `TaskService` | 任务管理 |

### 3.4 interface/handlers/ — 薄适配层

每个 Handler 模块暴露 `make_handlers(service, ...)` 工厂函数，返回 handler 函数字典。

**Handler 的约束**：
- 禁止 `import core.container`
- 禁止直接访问 `kernel.memory.*` 等内部
- 禁止直接创建 Repository
- 只允许 `import core.request`, `application.services.*`, `domain.exceptions.*`

### 3.5 infrastructure/di/bootstrap.py — 组合根

**整个项目中唯一允许实例化具体类的地方。**

`Bootstrap.run()` 按顺序装配：
1. `_build_infrastructure()` — Storage, LLM, Tools, Skills, Memory, Kernel, Bus, Harness, Scheduler
2. `_build_repositories()` — 所有 Repository 实例
3. `_build_domain_services()` — Paper/Collection/Note/Highlight/Progress/Task Service
4. `_build_application_services()` — Chat/Memory/Agent/Trace/Scheduler/Orchestrator Service
5. `_build_handlers()` — 通过 `make_handlers()` 注入服务，收集 handler 函数字典
6. `_register_agent_factories()` — 注册 10 种 Agent 工厂
7. `_register_scheduler_handlers()` — 注册调度器任务处理器
8. `_setup_routes()` — 绑定 HTTP 路由
9. `_setup_default_tasks()` — 创建默认定时任务（记忆压缩、健康报告）

---

## 4. 核心组件详解

### 4.1 AgentKernel — Agent 运行时内核

`AgentKernel` 是 Agent 的**门面（Facade）**，对外暴露统一接口，隐藏内部组件。

```python
class AgentKernel:
    def __init__(self, llm_client, tool_registry, skill_registry,
                 memory_manager, tool_executor):
        self._llm = llm_client          # 私有
        self._memory = memory_manager   # 私有
        self._tools = tool_registry     # 私有
        self._skills = skill_registry   # 私有
        self._executor = tool_executor  # 私有

    # --- Facade Methods ---
    async def complete_chat(self, messages, **kwargs) -> str
    async def run_skill(self, skill_name, **params) -> dict
    def search_rag(self, query, top_k=5) -> list[dict]
    def add_chat_message(self, role, content, metadata=None) -> None
    def get_chat_context(self, max_entries=None) -> list[dict]
    def clear_chat_session(self) -> None
    async def compress_memory(self) -> None
    def get_memory_stats(self) -> dict
    def save_long_term_memory(self, title, content, memory_type, tags, metadata=None) -> str
```

**为什么用 Facade？** 避免 Handler 和业务代码直接深入 `kernel.memory.short_term.add_message()` 等内部细节，降低耦合。

### 4.2 AgentHarness — Agent 生命周期管理

- **状态机**: `IDLE -> INITIALIZING -> RUNNING -> COMPLETED/FAILED/PAUSED -> DESTROYED`
- **线程池**: `WorkerPool` 控制并发执行
- **轨迹记录**: 每次 `execute()` 自动通过注入的 `ITraceRepository` 记录成功/失败轨迹
- **工厂模式**: Agent 类型通过 `register_factory()` 动态注册，支持扩展

### 4.3 三层记忆系统

```
Short-Term Memory          Long-Term Memory            RAG Memory
┌─────────────────┐       ┌─────────────────┐        ┌─────────────────┐
│ 最近对话上下文    │       │ 压缩归档的记忆    │        │ 论文向量知识库    │
│ 临时状态        │  ──▶  │ 持久化存储       │        │ 语义检索         │
│ 自动淘汰(50条)  │       │ 按类型/标签搜索   │        │ top_k 召回       │
└─────────────────┘       └─────────────────┘        └─────────────────┘
         │                           │                         │
         └───────────────────────────┴─────────────────────────┘
                                 ▼
                       MemoryCompressor
                       触发条件：对话轮数 >= 10
```

**注入式构造**: `MemoryManager` 通过构造函数接收 `short_term`, `long_term`, `rag`, `compressor`，禁止内部 `new`。

### 4.4 事件总线 (AgentBus)

- 发布/订阅模式，支持异步事件传递
- Scheduler 通过 Bus 发布 `system.health_check` 等系统事件
- Agent 之间通过 Bus 解耦通信

---

## 5. 多 LLM 架构

### 5.1 配置结构

```
Primary LLM  ──▶  主模型（默认使用）
  │
  ├── Fallback 1 ──▶ 备用模型 1（主模型失败时切换）
  └── Fallback 2 ──▶ 备用模型 2（备用 1 也失败时切换）

Dual Model Routing:
  ├── Flash Model ──▶ 简单任务（聊天、格式化、简单查询）
  └── Deep Model  ──▶ 复杂任务（分析、审核、失败诊断）
```

### 5.2 客户端类图

```
ILLMClient (ABC)
    ├── OpenAIClient          # 基础 OpenAI 协议客户端
    ├── FallbackLLMClient     # 顺序链式降级：primary -> backup1 -> backup2
    └── RoutingLLMClient      # 双模型路由：flash / deep
```

**降级策略**: `FallbackLLMClient.complete()` 依次尝试所有客户端，任一成功即返回，全部失败才抛出异常。

**路由策略**: `RoutingLLMClient.complete()` 根据 `model_type="flash"|"deep"` 参数选择对应模型。

---

## 6. 审核与失败处理机制

### 6.1 执行后处理 (WorkflowPostProcessor)

`AgentOrchestrator` 是纯工作流引擎，执行完步骤后委托 `WorkflowPostProcessor` 做后处理：

```python
class WorkflowPostProcessor:
    async def review_step(self, step, result):
        # 触发 Reviewer Agent 审核操作结果
        # 判断：操作是否正确、是否符合用户意图

    async def handle_failure(self, step, error):
        # 查询执行轨迹（TraceRepository）
        # 触发 FailureHandlerAgent 诊断失败类型
        # 决策：是否重试、重试策略、是否转人工
```

### 6.2 Reviewer Agent

- **触发时机**: 论文分析、翻译、对比等操作完成后
- **职责**: 检查输出质量、完整性、是否符合用户方向
- **使用模型**: Deep Model（高质量）

### 6.3 FailureHandler Agent

- **触发时机**: Agent 执行失败、返回异常
- **输入**: 执行轨迹（Trace）、错误信息、上下文
- **输出**: 失败类型分类（网络错误、模型错误、参数错误、业务逻辑错误）、是否建议重试、重试策略
- **使用模型**: Deep Model（深度推理）

---

## 7. 数据流示例

### 7.1 论文分析请求

```
HTTP POST /api/papers/{id}/analyze
    │
    ▼
[Paper Handler]  ──▶  parse request, extract paper_id
    │
    ▼
[PaperService.analyze_paper()]  ──▶  get paper from IPaperRepository
    │                                   build analysis prompt
    ▼
[AgentService.spawn_and_execute()]  ──▶  AgentHarness.spawn("analyzer")
    │                                         AgentHarness.execute()
    ▼
[AnalyzerAgent]  ──▶  AgentKernel.run()  ──▶  RoutingLLMClient (deep model)
    │                                              analyze abstract
    ▼
[WorkflowPostProcessor.review_step()]  ──▶  spawn "reviewer" agent
    │                                         audit analysis quality
    ▼
[TraceService.record()]  ──▶  ITraceRepository.create()
    │
    ▼
HTTP 200 {"analysis": {...}, "review": {...}}
```

### 7.2 智能对话请求

```
HTTP POST /api/chat
    │
    ▼
[Chat Handler]  ──▶  parse request (paperId, message)
    │
    ▼
[ChatService.chat()]  ──▶  IPaperRepository.get_by_id()
    │                         IMemoryManager.search_rag()
    │                         build RAG-enhanced prompt
    ▼
[RoutingLLMClient]  ──▶  model_type="flash" (简单对话)
    │                         complete(prompt)
    ▼
[IMemoryManager.add_chat_message()]  ──▶  save user + assistant messages
    │
    ▼
[IMemoryManager.compress()]  ──▶  if rounds >= 10, trigger compression
    │
    ▼
HTTP 200 {"reply": "...", "ragSources": [...]}
```

---

## 8. 目录结构

```
agent/
├── domain/
│   └── exceptions.py              # 领域异常体系
│
├── application/
│   ├── ports/
│   │   ├── infrastructure.py      # 基础设施端口 (ILLMClient, IStorage, ...)
│   │   └── repositories.py        # 仓库端口 (IPaperRepository, ...)
│   └── services/
│       ├── chat_service.py        # 对话业务逻辑
│       ├── memory_service.py      # 记忆业务逻辑
│       ├── agent_service.py       # Agent 业务逻辑
│       ├── trace_service.py       # 轨迹业务逻辑
│       ├── scheduler_service.py   # 调度器业务逻辑
│       └── orchestrator_service.py # 编排后处理
│
├── interface/
│   └── handlers/                  # HTTP 薄适配层（12 个模块）
│       ├── paper_handler.py
│       ├── collection_handler.py
│       ├── note_handler.py
│       ├── highlight_handler.py
│       ├── task_handler.py
│       ├── agent_handler.py
│       ├── reading_progress_handler.py
│       ├── chat_handler.py
│       ├── memory_handler.py
│       ├── scheduler_handler.py
│       ├── trace_handler.py
│       └── crawl_handler.py
│
├── infrastructure/
│   ├── di/
│   │   └── bootstrap.py           # 组合根（唯一实例化具体类）
│   └── logging.py                 # 结构化日志
│
├── core/                          # 技术实现
│   ├── config.py                  # 配置管理（.env）
│   ├── container.py               # DI 容器（非全局单例）
│   ├── http_server.py             # 手动 HTTP 服务器
│   ├── middleware.py              # CORS / Logging / Error 中间件
│   ├── request.py                 # Request / Response 封装
│   ├── router.py                  # 路由匹配
│   ├── storage.py                 # SQLite 封装
│   ├── scheduler.py               # 定时任务调度器
│   ├── llm_client.py              # LLM 客户端（OpenAI / Fallback / Routing）
│   ├── http_client.py             # 手动 HTTP 客户端
│   └── memory/                    # 三层记忆系统
│       ├── __init__.py            # MemoryManager（注入式构造）
│       ├── short_term.py          # 短期记忆
│       ├── long_term.py           # 长期记忆
│       ├── rag_memory.py          # RAG 向量记忆
│       └── compression.py         # 记忆压缩器
│
├── agent_framework/               # Agent 框架
│   ├── kernel.py                  # AgentKernel（Facade）
│   ├── skill.py                   # Skill 定义与注册
│   ├── tool.py                    # Tool 定义与注册
│   ├── memory.py                  # MemoryManager 重导出
│   └── middleware/                # Agent 中间件
│       ├── base.py
│       ├── audit.py               # 审计中间件
│       └── retry.py               # 重试中间件
│
├── harness/                       # Agent 生命周期管理
│   ├── harness.py                 # AgentHarness（注入 TraceRepository + Logger）
│   ├── orchestrator.py            # AgentOrchestrator（纯工作流引擎）
│   ├── state_machine.py           # Agent 状态机
│   └── worker_pool.py             # 线程池
│
├── bus/                           # 事件总线
│   └── bus.py                     # AgentBus（实现 IEventBus）
│
├── agents/                        # 各类 Agent 实现
│   ├── crawler.py
│   ├── analyzer.py
│   ├── translator.py
│   ├── reader.py
│   ├── note_taker.py
│   ├── comparer.py
│   ├── recommender.py
│   ├── citation.py
│   ├── reviewer.py                # 审核员 Agent
│   └── failure_handler.py         # 失败处理 Agent
│
├── skills/                        # 可复用技能
│   ├── translate.py
│   ├── paper_analyze.py
│   └── arxiv_crawl.py
│
├── tools/                         # 工具集
│   ├── file_system.py
│   ├── http_client.py
│   ├── pdf_parser.py
│   └── web_search.py
│
├── repositories/                  # 仓库实现（实现 I*Repository）
│   ├── paper_repo.py
│   ├── collection_repo.py
│   ├── note_repo.py
│   ├── highlight_repo.py
│   ├── reading_progress_repo.py
│   ├── task_repo.py
│   └── trace_repo.py
│
├── services/                      # 领域服务（实现业务逻辑）
│   ├── paper_service.py
│   ├── collection_service.py
│   ├── note_service.py
│   ├── highlight_service.py
│   ├── reading_progress_service.py
│   └── task_service.py
│
├── models/                        # 领域模型
│   ├── paper.py
│   ├── collection.py
│   ├── note.py
│   ├── highlight.py
│   ├── reading_progress.py
│   ├── task.py
│   └── trace.py
│
├── migrations/                    # 数据库迁移脚本
│   ├── 001_init.sql
│   ├── 002_enhance_analysis.sql
│   ├── 003_scheduler.sql
│   └── 004_trace.sql
│
├── main.py                        # 入口（~30行）
├── ARCHITECTURE.md                # 本文档
└── .env                           # 环境变量配置
```

---

## 9. 关键设计决策

| 决策 | 选择 | 理由 |
|------|------|------|
| 框架 | 零框架（asyncio + socket + sqlite3） | 最小依赖、完全可控、学习成本低 |
| 架构模式 | Clean Architecture / Ports & Adapters | 依赖方向明确、测试友好、可替换基础设施 |
| DI 方式 | 构造函数注入 + Bootstrap 组合根 | 显式依赖、无 Service Locator 反模式 |
| LLM 客户端 | 自实现 OpenAI 协议 + Fallback + Routing | 支持多厂商、自动降级、双模型路由 |
| Agent 注册 | Harness 工厂模式 | 动态扩展、延迟加载 |
| 记忆系统 | 三层架构（短时/长期/RAG） | 兼顾上下文、持久化、语义检索 |
| 日志 | 结构化 logging（非 print） | 可搜索、可过滤、生产友好 |

---

## 10. 扩展指南

### 添加新 Agent
1. 在 `agents/` 下新建 `xxx.py`，继承 `BaseAgent`
2. 在 `infrastructure/di/bootstrap.py` `_register_agent_factories()` 中注册工厂

### 添加新 Skill
1. 在 `skills/` 下新建 `xxx.py`，继承 `Skill` 并定义 `manifest`
2. `SkillRegistry.discover()` 自动加载

### 添加新 Repository
1. 在 `application/ports/repositories.py` 定义 `IXxxRepository`
2. 在 `repositories/` 下实现 `XxxRepository`
3. 在 `Bootstrap` 中注册并注入到 Service

### 添加新 LLM 提供商
1. 在 `core/llm_client.py` 中新增 Client 类（继承 `LLMClient`）
2. 在 `LLMClientFactory.create()` 中增加 provider 映射
