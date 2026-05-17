# Keep Reading - 架构设计文档

## 1. 架构演进：从单 Agent 到多 Agent Harness 系统

### 1.1 当前问题

| 问题 | 影响 | 解决方案 |
|------|------|---------|
| 单 Agent 单线程执行 | 无法并行处理多个论文任务 | **多 Agent 编排 + Worker Pool** |
| Agent 之间无通信 | 抓取 Agent 和分析 Agent 无法协作 | **Agent Bus + 消息队列** |
| 无 Harness 运行时 | Agent 生命周期不可控 | **Agent Harness (生命周期管理)** |
| 中间件仅 HTTP 层 | Agent 执行过程无法干预 | **Agent 中间件链 (pre/post hook)** |
| 论文功能单一 | 只支持抓取/分析/翻译 | **增加阅读、笔记、引用、对比等功能** |
| 无安全沙箱 | Agent 可执行任意文件操作 | **Capability 权限系统** |

### 1.2 参考 OpenClaw 的设计理念

OpenClaw（开源 Agent 框架）的核心设计：

1. **Multi-Agent Orchestration**：多个专业 Agent 协作完成复杂任务
2. **Agent Harness**：Agent 的生命周期管理（创建、调度、监控、销毁）
3. **Plugin/Hook System**：Agent 执行前后可插入自定义逻辑
4. **Capability-based Security**：基于能力的权限控制
5. **Event-driven Communication**：Agent 之间通过事件总线通信
6. **State Machine**：每个 Agent 有明确的状态流转

---

## 2. 新架构：Multi-Agent Harness System

### 2.1 总体架构图

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                              Agent Harness                                    │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │                    Agent Orchestrator (编排器)                          │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────────────────────┐ │  │
│  │  │ Scheduler│  │  Router  │  │  State   │  │   Conflict Resolver    │ │  │
│  │  │ (调度器) │  │ (路由器) │  │ Machine  │  │   (冲突解决器)          │ │  │
│  │  └──────────┘  └──────────┘  └──────────┘  └────────────────────────┘ │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                               │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │                      Agent Worker Pool (工作者池)                       │  │
│  │                                                                        │  │
│  │   ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │  │
│  │   │   Crawler    │  │  Analyzer    │  │  Translator  │              │  │
│  │   │   Agent      │  │   Agent      │  │   Agent      │              │  │
│  │   │  [Worker-1]  │  │  [Worker-2]  │  │  [Worker-3]  │  ...         │  │
│  │   └──────────────┘  └──────────────┘  └──────────────┘              │  │
│  │                                                                        │  │
│  │   ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │  │
│  │   │   Reader     │  │   NoteTaker  │  │  Comparer    │              │  │
│  │   │   Agent      │  │   Agent      │  │   Agent      │              │  │
│  │   │  [Worker-4]  │  │  [Worker-5]  │  │  [Worker-6]  │              │  │
│  │   └──────────────┘  └──────────────┘  └──────────────┘              │  │
│  │                                                                        │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                               │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │                       Agent Middleware Chain                            │  │
│  │                                                                        │  │
│  │   Request ──▶ [Auth] ──▶ [RateLimit] ──▶ [Audit] ──▶ [Capability]   │  │
│  │              ──▶ [Pre-Process] ──▶ [AGENT EXECUTE] ──▶ [Post-Process] │  │
│  │              ──▶ [ErrorHandle] ──▶ [Metrics] ──▶ Response             │  │
│  │                                                                        │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                               │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │                        Agent Bus (事件总线)                             │  │
│  │                                                                        │  │
│  │   Agent A ──publish──▶ │ Event Bus │ ◀──subscribe── Agent B          │  │
│  │   Agent C ──publish──▶ │           │ ◀──subscribe── Agent D          │  │
│  │                                                                        │  │
│  │   Event Types:                                                         │  │
│  │   • paper.crawled    ──▶ Analyzer Agent 收到后自动分析                │  │
│  │   • paper.analyzed   ──▶ Reader Agent 收到后更新阅读状态              │  │
│  │   • paper.translated ──▶ Reader Agent 收到后更新翻译缓存              │  │
│  │   • task.failed      ──▶ Orchestrator 收到后重试或报警               │  │
│  │                                                                        │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                               │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │                       Capability System (能力系统)                      │  │
│  │                                                                        │  │
│  │   Each Agent has capabilities:                                         │  │
│  │   • file.read  ──▶ Agent A: ✅   Agent B: ❌                          │  │
│  │   • file.write ──▶ Agent A: ❌   Agent B: ✅                          │  │
│  │   • net.http   ──▶ Agent A: ✅   Agent B: ✅                          │  │
│  │   • llm.call   ──▶ Agent A: ✅   Agent B: ✅                          │  │
│  │                                                                        │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                               │
└──────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                          Shared Infrastructure                                │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │
│  │  Memory  │  │  Storage │  │  Tool    │  │  LLM     │  │   HTTP       │  │
│  │  System  │  │ (SQLite) │  │ Registry │  │ Client   │  │  Server      │  │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘  └──────────────┘  │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 核心概念

#### 2.2.1 Agent Harness

Agent Harness 是 Agent 的**运行时容器**，负责：

- **生命周期管理**：创建 → 初始化 → 运行 → 暂停 → 销毁
- **资源隔离**：每个 Agent 独立的 Memory、Capability
- **状态机管理**：Agent 状态流转
- **健康检查**：监控 Agent 是否正常运行
- **优雅关闭**：Agent 关闭时保存状态

```python
class AgentHarness:
    """Agent 运行时容器"""

    async def spawn(self, agent_type: str, config: dict) -> AgentInstance:
        """创建 Agent 实例"""
        # 1. 创建 Agent 实例
        # 2. 分配 Capability
        # 3. 初始化 Memory
        # 4. 注册到 Worker Pool
        pass

    async def kill(self, agent_id: str) -> None:
        """销毁 Agent 实例"""
        # 1. 保存 Agent 状态
        # 2. 释放资源
        # 3. 从 Worker Pool 移除
        pass

    async def pause(self, agent_id: str) -> None:
        """暂停 Agent"""
        pass

    async def resume(self, agent_id: str) -> None:
        """恢复 Agent"""
        pass
```

#### 2.2.2 Agent Orchestrator

Agent Orchestrator 是**多 Agent 编排器**，负责：

- **任务分解**：将复杂任务分解为子任务
- **Agent 路由**：根据子任务类型分发给对应 Agent
- **依赖管理**：管理子任务之间的依赖关系
- **结果聚合**：收集所有子任务结果并聚合

```python
class AgentOrchestrator:
    """Agent 编排器"""

    async def execute_workflow(self, workflow: Workflow) -> WorkflowResult:
        """执行工作流"""
        # 1. 解析工作流图
        # 2. 拓扑排序确定执行顺序
        # 3. 并行执行无依赖的 Agent
        # 4. 等待依赖完成后执行后续 Agent
        # 5. 聚合结果
        pass
```

#### 2.2.3 Agent Bus

Agent Bus 是**事件总线**，负责 Agent 之间的异步通信：

- **发布/订阅**：Agent 可以发布事件，其他 Agent 订阅事件
- **事件路由**：根据事件类型路由到对应的订阅者
- **持久化**：重要事件持久化到数据库
- **重试机制**：订阅者失败时自动重试

#### 2.2.4 Capability System

Capability System 是**权限控制系统**，每个 Agent 只能执行被授权的操作：

- **Capability 定义**：`file.read`, `file.write`, `net.http`, `llm.call`, `db.query`
- **Capability 分配**：创建 Agent 时分配能力集
- **Capability 检查**：Agent 执行操作前检查是否有对应 Capability
- **Capability 升级**：运行时动态升级/降级能力

---

## 3. Agent 设计

### 3.1 Agent 类型

| Agent | 职责 | 能力 | 触发方式 |
|-------|------|------|---------|
| **CrawlerAgent** | 抓取论文 | `net.http`, `file.write` | 手动 / 定时调度 |
| **AnalyzerAgent** | 分析论文 | `file.read`, `llm.call`, `db.query` | 论文抓取后自动 |
| **TranslatorAgent** | 翻译论文 | `file.read`, `llm.call`, `db.write` | 手动 / 分析后自动 |
| **ReaderAgent** | 论文阅读辅助 | `file.read`, `db.query` | 用户打开阅读器 |
| **NoteTakerAgent** | 笔记管理 | `db.query`, `db.write`, `llm.call` | 用户添加笔记 |
| **ComparerAgent** | 论文对比 | `db.query`, `llm.call` | 用户选择多篇论文 |
| **RecommenderAgent** | 论文推荐 | `db.query`, `llm.call` | 基于收藏/阅读历史 |
| **CitationAgent** | 引用分析 | `net.http`, `db.write` | 分析后自动 |

### 3.2 Agent 状态机

```
┌─────────┐    spawn()    ┌─────────┐    start()    ┌─────────┐
│  IDLE   │ ────────────▶ │ INITIAL │ ────────────▶ │ RUNNING │
└─────────┘               └─────────┘               └────┬────┘
                              │                          │
                              │ pause()                  │ complete()
                              ▼                          ▼
                         ┌─────────┐               ┌─────────┐
                         │ PAUSED  │ ◀── resume()  │COMPLETED│
                         └─────────┘               └────┬────┘
                              │                         │
                              │                         │
                         ┌────┴────┐               ┌────┴────┐
                         │  ERROR  │               │DESTROYED│
                         └─────────┘               └─────────┘
```

### 3.3 Agent 执行流程

```
┌──────────────┐
│   Request    │
└──────┬───────┘
       │
       ▼
┌──────────────────────────────────────────────────────────┐
│                  Agent Middleware Chain                   │
│  ┌────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐  │
│  │  Auth  │ │Rate Limit│ │  Audit   │ │ Capability   │  │
│  │ Check  │ │  Check   │ │  Log     │ │  Check       │  │
│  └────┬───┘ └────┬─────┘ └────┬─────┘ └──────┬───────┘  │
│       │          │            │              │          │
│       ▼          ▼            ▼              ▼          │
│  ┌────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐  │
│  │Pre     │ │  Agent   │ │  Post    │ │   Metrics    │  │
│  │Process │ │ Execute  │ │ Process  │ │   Log        │  │
│  └────┬───┘ └────┬─────┘ └────┬─────┘ └──────┬───────┘  │
│       │          │            │              │          │
└───────┼──────────┼────────────┼──────────────┼──────────┘
        │          │            │              │
        ▼          ▼            ▼              ▼
┌──────────────┐
│   Response   │
└──────────────┘
```

---

## 4. 中间件系统

### 4.1 Agent 中间件

每个 Agent 执行前后都可以插入中间件：

```python
class AgentMiddleware:
    """Agent 中间件基类"""

    async def before_execute(self, agent: Agent, context: ExecutionContext):
        """Agent 执行前调用"""
        pass

    async def after_execute(self, agent: Agent, context: ExecutionContext, result: Result):
        """Agent 执行后调用"""
        pass

    async def on_error(self, agent: Agent, context: ExecutionContext, error: Exception):
        """Agent 执行出错时调用"""
        pass
```

### 4.2 内置中间件

| 中间件 | 说明 | 执行时机 |
|--------|------|---------|
| **AuthMiddleware** | 验证 Agent 身份 | before |
| **RateLimitMiddleware** | 限制 Agent 调用频率 | before |
| **AuditMiddleware** | 记录 Agent 操作日志 | before + after |
| **CapabilityMiddleware** | 检查 Agent 能力权限 | before |
| **RetryMiddleware** | Agent 失败时自动重试 | on_error |
| **MetricsMiddleware** | 收集 Agent 执行指标 | after |
| **MemoryMiddleware** | 自动管理 Agent 记忆 | before + after |
| **EventMiddleware** | 自动发布事件到 Agent Bus | after |

---

## 5. 论文操作功能扩展

### 5.1 功能矩阵

| 功能 | 说明 | Agent | 优先级 |
|------|------|-------|--------|
| **抓取** | 从 arXiv 等源获取论文 | CrawlerAgent | P0 |
| **元数据解析** | 提取标题、作者、分类 | CrawlerAgent | P0 |
| **PDF 下载** | 下载 PDF 到本地 | CrawlerAgent | P0 |
| **AI 分析** | 摘要、创新点、方法 | AnalyzerAgent | P0 |
| **翻译** | 段落级中英翻译 | TranslatorAgent | P0 |
| **阅读器** | 双栏对照阅读 | ReaderAgent | P0 |
| **收藏夹** | 分类管理论文 | NoteTakerAgent | P1 |
| **笔记** | 添加阅读笔记 | NoteTakerAgent | P1 |
| **高亮** | 文本高亮标注 | ReaderAgent | P1 |
| **论文对比** | 多篇论文横向对比 | ComparerAgent | P1 |
| **引用分析** | 引用关系图谱 | CitationAgent | P2 |
| **推荐** | 基于兴趣推荐论文 | RecommenderAgent | P2 |
| **引用格式** | 导出 BibTeX/APA | CitationAgent | P2 |
| **阅读进度** | 追踪阅读进度 | ReaderAgent | P1 |
| **关键词提取** | 自动提取关键词 | AnalyzerAgent | P1 |
| **图表提取** | 提取论文中的图表 | AnalyzerAgent | P2 |
| **公式解析** | LaTeX 公式渲染 | ReaderAgent | P2 |

### 5.2 论文生命周期

```
抓取 ──▶ 解析 ──▶ 存储 ──▶ AI分析 ──▶ 翻译 ──▶ 阅读 ──▶ 笔记 ──▶ 收藏
 │        │        │        │         │        │        │        │
 │        │        │        │         │        │        │        │
 ▼        ▼        ▼        ▼         ▼        ▼        ▼        ▼
Crawler  Crawler  Storage Analyzer Translator Reader  NoteTaker Collection
Agent    Agent             Agent    Agent     Agent   Agent     Service
```

---

## 6. 目录结构（新架构）

```
keep-reading/
├── apps/
│   ├── web/                          # React 前端
│   └── agent/                        # Agent 后端
│       ├── main.py                   # 入口
│       ├── config.py                 # 配置管理
│       ├── harness/                  # Agent Harness (运行时)
│       │   ├── __init__.py
│       │   ├── harness.py            # Agent Harness 主类
│       │   ├── orchestrator.py       # Agent 编排器
│       │   ├── worker_pool.py        # Worker 线程池
│       │   ├── state_machine.py      # Agent 状态机
│       │   └── lifecycle.py          # 生命周期管理
│       ├── agent_framework/          # Agent 框架核心
│       │   ├── __init__.py
│       │   ├── kernel.py             # Agent 运行时内核
│       │   ├── agent.py              # Agent 基类
│       │   ├── memory.py             # 记忆系统
│       │   ├── planner.py            # ReAct 规划器
│       │   ├── executor.py           # 执行器
│       │   ├── context.py            # 上下文管理
│       │   ├── tool.py               # 工具系统
│       │   ├── skill.py              # 技能系统
│       │   └── middleware/           # Agent 中间件
│       │       ├── __init__.py
│       │       ├── base.py           # 中间件基类
│       │       ├── auth.py           # 认证中间件
│       │       ├── rate_limit.py     # 限流中间件
│       │       ├── audit.py          # 审计中间件
│       │       ├── capability.py     # 能力检查中间件
│       │       ├── retry.py          # 重试中间件
│       │       ├── metrics.py        # 指标中间件
│       │       └── event.py          # 事件中间件
│       ├── agents/                   # 具体 Agent 实现
│       │   ├── __init__.py
│       │   ├── base.py               # Agent 基类
│       │   ├── crawler.py            # 抓取 Agent
│       │   ├── analyzer.py           # 分析 Agent
│       │   ├── translator.py         # 翻译 Agent
│       │   ├── reader.py             # 阅读 Agent
│       │   ├── note_taker.py         # 笔记 Agent
│       │   ├── comparer.py           # 对比 Agent
│       │   ├── recommender.py        # 推荐 Agent
│       │   └── citation.py           # 引用 Agent
│       ├── bus/                      # Agent Bus (事件总线)
│       │   ├── __init__.py
│       │   ├── bus.py                # 事件总线
│       │   ├── events.py             # 事件定义
│       │   └── subscribers.py        # 事件订阅者
│       ├── capability/               # 能力系统
│       │   ├── __init__.py
│       │   ├── registry.py           # 能力注册表
│       │   ├── checker.py            # 能力检查器
│       │   └── permissions.py        # 权限定义
│       ├── tools/                    # 工具实现
│       │   ├── __init__.py
│       │   ├── file_system.py
│       │   ├── http_client.py
│       │   ├── pdf_parser.py
│       │   ├── web_search.py
│       │   └── llm_tool.py           # LLM 调用工具
│       ├── skills/                   # 技能实现
│       │   ├── __init__.py
│       │   ├── arxiv_crawl.py
│       │   ├── paper_analyze.py
│       │   ├── translate.py
│       │   ├── paper_compare.py      # 论文对比技能
│       │   └── paper_recommend.py    # 论文推荐技能
│       ├── core/                     # 核心基础设施
│       │   ├── __init__.py
│       │   ├── config.py
│       │   ├── container.py
│       │   ├── event_bus.py
│       │   ├── http_server.py
│       │   ├── http_client.py
│       │   ├── llm_client.py
│       │   ├── middleware.py         # HTTP 中间件
│       │   ├── request.py
│       │   ├── router.py
│       │   ├── storage.py
│       │   └── task_queue.py
│       ├── models/                   # 数据模型
│       │   ├── __init__.py
│       │   ├── paper.py
│       │   ├── collection.py
│       │   ├── task.py
│       │   ├── note.py               # 笔记模型
│       │   ├── highlight.py          # 高亮模型
│       │   ├── reading_progress.py   # 阅读进度模型
│       │   └── agent.py              # Agent 实例模型
│       ├── repositories/             # 数据访问层
│       │   ├── __init__.py
│       │   ├── paper_repo.py
│       │   ├── collection_repo.py
│       │   ├── task_repo.py
│       │   ├── note_repo.py          # 笔记 Repository
│       │   ├── highlight_repo.py     # 高亮 Repository
│       │   └── agent_repo.py         # Agent Repository
│       ├── services/                 # 业务逻辑层
│       │   ├── __init__.py
│       │   ├── paper_service.py
│       │   ├── collection_service.py
│       │   ├── crawl_service.py
│       │   ├── task_service.py
│       │   ├── note_service.py       # 笔记服务
│       │   ├── read_service.py       # 阅读服务
│       │   └── compare_service.py    # 对比服务
│       ├── handlers/                 # HTTP 处理器
│       │   ├── __init__.py
│       │   ├── paper_handler.py
│       │   ├── collection_handler.py
│       │   ├── crawl_handler.py
│       │   ├── task_handler.py
│       │   ├── config_handler.py
│       │   ├── note_handler.py       # 笔记 Handler
│       │   └── read_handler.py       # 阅读 Handler
│       ├── prompts/                  # LLM Prompt 模板
│       │   ├── analysis.py
│       │   ├── translation.py
│       │   ├── comparison.py         # 对比 Prompt
│       │   └── recommendation.py     # 推荐 Prompt
│       ├── migrations/               # 数据库迁移
│       │   └── 001_init.sql
│       ├── data/                     # 数据目录
│       │   └── keep_reading.db
│       ├── papers/                   # PDF 存储
│       └── requirements.txt
│
├── packages/
│   ├── shared/                       # 共享类型
│   └── ts-config/                    # TS 配置
│
├── docker-compose.yml
├── Makefile
└── .env.example
```

---

## 7. 关键技术决策

### 7.1 为什么用 Multi-Agent？

- **职责分离**：每个 Agent 只负责一个领域，代码更清晰
- **并行执行**：多个 Agent 可同时处理不同论文
- **独立扩展**：可以单独扩展某个 Agent 的 Worker 数量
- **容错隔离**：一个 Agent 崩溃不影响其他 Agent
- **可替换性**：可以独立升级/替换某个 Agent

### 7.2 为什么用 Harness？

- **生命周期管理**：Agent 的创建、运行、暂停、销毁统一控制
- **资源隔离**：每个 Agent 有独立的 Memory 和 Capability
- **监控**：Harness 监控所有 Agent 的健康状态
- **调度**：Harness 根据负载动态调度 Agent

### 7.3 为什么用中间件链？

- **可插拔**：随时添加/移除中间件
- **关注点分离**：认证、限流、审计等逻辑独立
- **复用**：中间件可在不同 Agent 间复用
- **测试**：每个中间件可独立测试

### 7.4 为什么用 Capability 系统？

- **安全**：Agent 只能执行被授权的操作
- **最小权限**：每个 Agent 只有完成任务所需的最小能力
- **可审计**：所有能力使用都有记录
- **动态调整**：运行时动态升级/降级能力

---

## 8. 执行流程示例

### 8.1 论文抓取 + 分析 + 翻译 工作流

```
用户触发: POST /api/crawl
    │
    ▼
┌──────────────────────────────────────────────────────────────┐
│                    Orchestrator 编排器                        │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │  Workflow: Crawl → Analyze → Translate                  │ │
│  │  Dependencies: Analyze depends on Crawl                 │ │
│  │                Translate depends on Analyze             │ │
│  └─────────────────────────────────────────────────────────┘ │
└──────────────────────────────┬───────────────────────────────┘
                               │
              ┌────────────────┼────────────────┐
              ▼                ▼                ▼
     ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
     │ CrawlerAgent │ │AnalyzerAgent │ │TranslatorAgent│
     │  [Worker-1]  │ │  [Worker-2]  │ │  [Worker-3]  │
     └──────┬───────┘ └──────┬───────┘ └──────┬───────┘
            │                │                │
            ▼                ▼                ▼
     ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
     │  Capability  │ │  Capability  │ │  Capability  │
     │  Middleware  │ │  Middleware  │ │  Middleware  │
     └──────┬───────┘ └──────┬───────┘ └──────┬───────┘
            │                │                │
            ▼                ▼                ▼
     ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
     │  Execute     │ │  Execute     │ │  Execute     │
     │  Crawl       │ │  Analyze     │ │  Translate   │
     └──────┬───────┘ └──────┬───────┘ └──────┬───────┘
            │                │                │
            ▼                ▼                ▼
     ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
     │  Event:      │ │  Event:      │ │  Event:      │
     │  paper.      │ │  paper.      │ │  paper.      │
     │  crawled     │ │  analyzed    │ │  translated  │
     └──────┬───────┘ └──────┬───────┘ └──────┬───────┘
            │                │                │
            ▼                ▼                ▼
     ┌─────────────────────────────────────────────────┐
     │              Agent Bus (Event Bus)               │
     │  • AnalyzerAgent 订阅 paper.crawled              │
     │  • TranslatorAgent 订阅 paper.analyzed           │
     │  • ReaderAgent 订阅 paper.translated             │
     └─────────────────────────────────────────────────┘
```

### 8.2 Agent 执行详细流程

```
用户请求: "分析论文 paper-123"
    │
    ▼
┌──────────────────────────────────────────────────────────────┐
│  1. Orchestrator 创建工作流                                    │
│     - Step 1: 读取论文 (ReaderAgent)                          │
│     - Step 2: 分析论文 (AnalyzerAgent)                        │
│     - Step 3: 保存结果 (Storage)                              │
└──────────────────────────────┬───────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────┐
│  2. Harness 创建 AnalyzerAgent 实例                            │
│     - 分配 Capability: [file.read, llm.call, db.write]       │
│     - 初始化 Memory                                          │
│     - 注册到 Worker Pool                                     │
└──────────────────────────────┬───────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────┐
│  3. Middleware Chain 执行                                     │
│     [Auth] → [RateLimit] → [Audit] → [Capability]            │
│     → [PreProcess] → [Agent Execute] → [PostProcess]         │
│     → [Event] → [Metrics]                                    │
└──────────────────────────────┬───────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────┐
│  4. Agent 执行 (ReAct 循环)                                    │
│     Thought: "需要读取论文 PDF"                                │
│     Action: pdf_parser(path="papers/123.pdf")                │
│     Observation: "论文文本内容..."                            │
│     Thought: "需要调用 LLM 分析"                              │
│     Action: llm.call(prompt="分析论文...")                    │
│     Observation: "分析结果 JSON"                              │
│     Thought: "任务完成"                                       │
│     Action: finish(answer="分析结果")                         │
└──────────────────────────────┬───────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────┐
│  5. 保存结果 + 发布事件                                        │
│     - 保存到 paper_analyses 表                                │
│     - 发布 event: paper.analyzed                              │
│     - TranslatorAgent 收到事件后自动翻译                      │
└──────────────────────────────────────────────────────────────┘
```

---

## 9. 后续实现规划

### Phase 1: Harness + Orchestrator + Multi-Agent
- [ ] 实现 Agent Harness（生命周期管理）
- [ ] 实现 Agent Orchestrator（工作流编排）
- [ ] 实现 Agent Worker Pool
- [ ] 实现 Agent 状态机
- [ ] 重构现有 Agent 为 Harness 下的 Agent

### Phase 2: Agent Middleware + Capability
- [ ] 实现 Agent 中间件基类
- [ ] 实现认证/限流/审计/重试中间件
- [ ] 实现 Capability 系统
- [ ] 实现 Capability 检查中间件

### Phase 3: Agent Bus + Event System
- [ ] 实现 Agent Bus（事件总线）
- [ ] 定义事件类型
- [ ] 实现事件订阅/发布
- [ ] 实现事件持久化

### Phase 4: 新 Agent + 新功能
- [ ] 实现 ReaderAgent（阅读辅助）
- [ ] 实现 NoteTakerAgent（笔记管理）
- [ ] 实现 ComparerAgent（论文对比）
- [ ] 实现 RecommenderAgent（论文推荐）
- [ ] 实现 CitationAgent（引用分析）

### Phase 5: 前端对接
- [ ] 阅读器页面（双栏对照）
- [ ] 笔记/高亮功能
- [ ] 论文对比页面
- [ ] 推荐页面
