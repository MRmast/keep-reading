# Keep Reading Agent - 系统功能总览

## 一、系统概述

Keep Reading Agent 是一个**从零手动实现**的多 Agent 论文阅读系统。不使用任何 Web 框架、ORM、任务队列 SDK 或 LLM SDK，所有基础设施（HTTP 服务器、路由、存储、任务调度、LLM 客户端）均基于 Python 标准库和 `httpx`、`sqlite3` 手动构建。

系统核心目标是：**自动抓取论文 → AI 深度分析（主题/创新度/相关性）→ 多 Agent 协作处理 → 人机对话答疑**，全流程由 Agent Harness 容器管理生命周期。

---

## 二、核心架构

```
┌─────────────────────────────────────────────────────────────┐
│                    HTTP Server (asyncio + socket)            │
│  手动解析 HTTP 请求字节流 → Router 分发 → Middleware 链       │
│  - CORS / Logging / Error 中间件                             │
└──────────────────────────────┬──────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────┐
│                      API Handlers (45 routes)                │
│  Papers | Collections | Notes | Highlights | Chat | Tasks    │
│  Agents | Crawl | Compare | Recommend | Citation | Memory    │
└──────────────────────────────┬──────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────┐
│                      Service + Repository Layer              │
│  手写 SQL + SQLite + Repository 模式，零 ORM                 │
└──────────────────────────────┬──────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────┐
│                    Multi-Agent Harness System                │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │   Harness   │  │ Orchestrator│  │    Bus      │         │
│  │(生命周期管理)│  │ (工作流编排) │  │ (事件总线)   │         │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘         │
│         └─────────────────┼─────────────────┘                │
│                           │                                  │
│  ┌────────────────────────▼────────────────────────┐         │
│  │              8 个 Specialized Agents             │         │
│  │  Crawler | Analyzer | Translator | Reader        │         │
│  │  NoteTaker | Comparer | Recommender | Citation   │         │
│  └──────────────────────────────────────────────────┘         │
│                           │                                  │
│  ┌────────────────────────▼────────────────────────┐         │
│  │              Agent Framework Kernel              │         │
│  │  Memory(3层) | ToolRegistry | SkillRegistry      │         │
│  │  LLMClient | ReAct Planner | ToolExecutor        │         │
│  └──────────────────────────────────────────────────┘         │
└─────────────────────────────────────────────────────────────┘
```

---

## 三、八大 Agent 及其职责

| Agent | 类型 | 能力 | 核心功能 |
|-------|------|------|----------|
| **Crawler** | crawler | net.http, file.write, db.write | 从 arXiv 抓取论文，下载 PDF，解析 RSS/XML |
| **Analyzer** | analyzer | file.read, llm.call, db.query, db.write | 深度分析论文：主题分类、创新点评分、相关性分析 |
| **Translator** | translator | file.read, llm.call, db.query, db.write | 逐段翻译论文为中文 |
| **Reader** | reader | file.read, db.query, db.write | 管理阅读进度 |
| **NoteTaker** | note_taker | db.query, db.write, llm.call | 笔记增删查 |
| **Comparer** | comparer | db.query, llm.call, db.write | 多论文对比分析 |
| **Recommender** | recommender | db.query, llm.call | 基于阅读历史推荐论文 |
| **Citation** | citation | net.http, db.query, db.write | 生成 BibTeX / APA 引用格式 |

### Agent 状态机
```
IDLE → INITIALIZING → RUNNING → COMPLETED/FAILED/PAUSED → DESTROYED
```

每个 Agent 实例由 Harness 管理：
- `spawn()` 创建 → 工厂函数初始化
- `execute()` 在 Worker Pool（asyncio.Semaphore）中运行
- `kill() / pause() / resume()` 生命周期控制
- 健康检查：5 分钟无心跳自动销毁

---

## 四、三层记忆系统（HTML 文件存储）

系统完全不使用 Markdown，所有持久化记忆均为 **HTML 文件**。

### 4.1 短时记忆 (Short-term Memory)
- **存储位置**：内存（Python list）
- **容量**：50 条，超出时触发压缩
- **内容**：当前会话的对话历史、Thought、Observation
- **特点**：支持 token 估算，满时自动调用压缩器

### 4.2 长期记忆 (Long-term Memory)
- **存储位置**：`data/memory/long_term/*.html`
- **格式**：完整 HTML 文档，含 meta 标签（doc_id, doc_type, created_at, tags）
- **检索**：支持按标签搜索、按类型搜索
- **归档**：30 天以上的记忆自动压缩为月度归档 HTML 文件

### 4.3 RAG 知识库 (RAG Memory)
- **存储位置**：`data/memory/rag/papers/*.html`
- **向量索引**：手动实现 TF-IDF + 余弦相似度，零外部库
  - 分词：正则提取英文单词 + 中文字符序列
  - 向量：`TF * IDF` 计算
  - 检索：余弦相似度排序返回 Top-K
- **聚合文件**：自动生成 `corpus.html` 包含所有论文概览

### 4.4 记忆压缩（参考 OpenClaw）
```
短时记忆溢出（>30 条）
  → 按角色聚类（user/assistant/thought/observation）
  → 生成聚类摘要 HTML（含时间线、关键内容）
  → 存入长期记忆
  → 清空短时记忆
```

---

## 五、论文分析流程

### 5.1 分析维度
当 Analyzer Agent 处理论文时，LLM 会输出以下结构化分析：

| 维度 | 说明 |
|------|------|
| **Topics** | 论文主题分类（如 CV、NLP、RL） |
| **Tags** | 技术标签（如 Transformer、CNN） |
| **Innovation Score** | 创新度 1-10 分 |
| **Innovation Points** | 具体创新点列表 |
| **Relevance Score** | 与用户研究方向的相关性 1-10 分 |
| **Relevance Analysis** | 详细相关性评估，指出具体联系 |
| **Reference Value** | 是否值得借鉴，如何适配到用户工作 |
| **Quality Score** | 整体学术质量 1-10 分 |
| **Summary / Key Points / Methodology / Conclusion** | 常规分析内容 |

### 5.2 分析后自动处理
1. 保存分析结果到 `paper_analyses` 表
2. 更新 `papers` 表的 topics, innovation_score, relevance_score
3. **自动加入 RAG**：论文标题+摘要+全文+关键要点 → TF-IDF 索引

---

## 六、论文对话系统

### 6.1 对话上下文构建
用户与某篇论文对话时，LLM 获得的上下文包括：
- 论文完整元数据（标题、作者、摘要、主题、评分）
- 完整分析结果（创新点、方法论、结论、相关性分析）
- **RAG 检索**：用户问题在知识库中检索到的相关论文（作为背景对比）
- 最近 10 轮对话历史（短时记忆）

### 6.2 多轮对话
- 每轮对话保存到短时记忆
- 记忆满 6000 tokens 时自动压缩到长期记忆
- 支持查看/清空对话历史

### 6.3 研究方向配置
- 用户在 Settings 页面设置研究方向
- 存储在长期记忆的 HTML 文件中
- Analyzer 分析论文时自动传入，用于评估 `relevance_score`

---

## 七、API 路由总览（45 个）

### Papers
- `GET /api/papers` - 列表（支持分页、搜索、筛选）
- `GET /api/papers/{id}` - 详情（含 analysis）
- `POST /api/papers` - 创建
- `DELETE /api/papers/{id}` - 删除
- `POST /api/papers/{id}/analyze` - 启动 Analyzer Agent
- `POST /api/papers/{id}/translate` - 启动 Translator Agent

### Collections
- `GET/POST /api/collections` - 列表/创建
- `GET/PUT/DELETE /api/collections/{id}` - CRUD
- `POST /api/collections/{id}/papers` - 添加论文
- `DELETE /api/collections/{id}/papers/{paperId}` - 移除论文

### Notes & Highlights
- `GET/POST /api/notes` - 笔记列表/创建
- `DELETE /api/notes/{id}` - 删除笔记
- `GET/POST /api/highlights` - 高亮列表/创建
- `DELETE /api/highlights/{id}` - 删除高亮

### Chat
- `POST /api/chat` - 论文对话（核心功能）
- `GET /api/chat/history` - 对话历史
- `DELETE /api/chat/history` - 清空历史

### Crawl & Agent Tasks
- `POST /api/crawl` - 抓取论文
- `POST /api/compare` - 多论文对比
- `POST /api/recommend` - 推荐论文
- `GET /api/papers/{id}/citation` - 获取引用

### Agent Management
- `GET /api/agents` - 列出所有 Agent 实例
- `GET /api/agents/{id}` - Agent 详情
- `DELETE /api/agents/{id}` - 销毁 Agent
- `POST /api/agents/{id}/pause` - 暂停
- `POST /api/agents/{id}/resume` - 恢复
- `GET /api/agents/stats` - Harness 统计

### Memory
- `GET /api/memory/stats` - 记忆系统统计
- `POST /api/memory/compress` - 手动压缩记忆
- `GET /api/memory/rag/search?q=...` - RAG 检索
- `GET /api/memory/long-term` - 长期记忆列表

### Tasks & Progress
- `GET/POST /api/tasks` - 任务管理
- `GET/POST /api/reading-progress` - 阅读进度

---

## 八、前端界面

### Paper Detail 页面
- **评分展示**：创新度 / 相关性（进度条可视化）
- **标签云**：Topics（蓝色）+ Tags（灰色）
- **创新点列表**：带序号编号，独立区块
- **相关性分析**：评估与用户方向的联系
- **借鉴意义**：具体建议如何引用或适配
- **Chat 按钮**：打开论文专属对话框

### Chat Dialog
- 浮动对话框，显示论文标题
- 用户/Assistant 消息气泡（左右对齐）
- 支持 Enter 发送、Shift+Enter 换行
- 加载状态动画

### Settings 页面
- 研究方向文本框（保存后影响所有新论文分析）
- 三层记忆系统说明卡片

---

## 九、关键技术决策

| 决策 | 方案 | 原因 |
|------|------|------|
| HTTP 服务器 | 手动 asyncio + socket | 零框架依赖，完全控制协议 |
| 数据持久化 | sqlite3 + 手写 SQL | 无 ORM 开销，SQL 可控 |
| 任务调度 | asyncio.Queue + Semaphore | 替代 Celery，轻量可理解 |
| LLM 调用 | httpx 手动请求 | 统一接口支持多 Provider |
| 记忆存储 | HTML 文件（非 Markdown） | 用户要求，天然浏览器可读 |
| 向量检索 | 手动 TF-IDF + 余弦相似度 | 零外部库（无 numpy/faiss） |
| Agent 架构 | Harness + Orchestrator + Bus | 参考 OpenClaw，支持多 Agent 协作 |

---

## 十、数据模型

### papers 表（核心）
```sql
id, source, source_id, title, authors, abstract,
categories, tags, topics, metadata,
innovation_score, relevance_score, user_direction,
status, created_at, updated_at
```

### paper_analyses 表（分析结果）
```sql
id, paper_id, summary, key_points, methodology, conclusion,
related_works, quality_score, innovation_points,
relevance_analysis, reference_value, raw_analysis, model_used
```

### 其他表
collections, paper_collections, notes, highlights, reading_progress, tasks, agent_instances

---

## 十一、启动方式

```bash
cd apps/agent

# 1. 安装依赖（仅 4 个外部库）
pip install -r requirements.txt

# 2. 配置环境变量（可选）
export LLM_API_KEY="your-key"
export LLM_PROVIDER="openai"  # 或 deepseek
export LLM_MODEL="gpt-4o-mini"

# 3. 启动服务
python main.py
```

服务启动后会自动：
1. 初始化 SQLite 数据库（执行 migrations）
2. 注册 4 个 Tool + 3 个 Skill
3. 注册 8 个 Agent 工厂到 Harness
4. 启动 Agent Bus 事件总线
5. 启动 Agent 健康检查（30s 间隔）
6. 绑定 45 个 HTTP 路由
7. 在 `0.0.0.0:8000` 监听

前端：
```bash
cd apps/web
npm run dev
# 访问 http://localhost:5173
```

---

## 十二、文件结构

```
apps/agent/
├── main.py                 # 入口：组装所有组件
├── core/
│   ├── http_server.py      # 手动 HTTP 服务器
│   ├── router.py           # 手动路由（支持路径参数）
│   ├── middleware.py       # CORS / Logging / Error
│   ├── request.py          # Request / Response 对象
│   ├── storage.py          # SQLite 抽象（手写 SQL）
│   ├── container.py        # 手动依赖注入容器
│   ├── llm_client.py       # 手动 LLM HTTP 客户端
│   ├── config.py           # 手动配置管理
│   └── memory/             # 三层记忆系统
│       ├── html_store.py   # HTML 文件存储基类
│       ├── short_term.py   # 短时记忆
│       ├── long_term.py    # 长期记忆（HTML）
│       ├── rag_memory.py   # RAG 向量知识库
│       └── compression.py  # 记忆压缩
├── agent_framework/
│   ├── kernel.py           # Agent 运行时内核
│   ├── memory.py           # 记忆管理入口
│   ├── tool.py             # 工具注册中心
│   ├── skill.py            # 技能注册中心
│   └── middleware/         # Agent 中间件链
├── agents/                 # 8 个 Agent 实现
├── harness/                # Harness + Orchestrator + Worker Pool
├── bus/                    # Agent Bus 事件总线
├── capability/             # 能力权限系统
├── handlers/               # 15 个 HTTP Handler
├── services/               # 业务逻辑层
├── repositories/           # 数据访问层（手写 SQL）
├── models/                 # 纯 Python dataclass 模型
├── skills/                 # 技能实现
├── tools/                  # 工具实现
├── migrations/             # SQL 迁移脚本
└── docs/                   # 架构文档
```
