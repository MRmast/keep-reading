# 论文抓取 / 阅读 / 分析 Agent 技术架构

## 1. 项目目标

构建一个面向科研场景的 Agent 系统，具备以下核心能力：

1. 从多个论文源持续抓取论文元数据与 PDF。
2. 对论文内容做结构化解析、切分、索引与持久化。
3. 基于 LLM 对论文进行摘要、方法拆解、创新点提取、局限性分析和主题归类。
4. 支持按主题、作者、机构、年份、引用关系进行检索与追踪。
5. 生成可消费的输出，例如日报、周报、专题综述、相似论文推荐、阅读列表。

## 2. 架构原则

首版采用`模块化单体 + 异步任务`，不要一开始做微服务。

原因：

1. 论文抓取、解析、索引、分析高度耦合，早期拆服务会放大开发和运维成本。
2. Agent 场景的主要复杂度在任务编排、数据质量、模型调用和幂等性，不在服务拆分。
3. 后续若吞吐上涨，可按任务边界平滑拆分为独立 worker 或服务。

## 3. 总体分层

```mermaid
flowchart TD
    A["Paper Sources<br/>arXiv / OpenAlex / Crossref / Semantic Scholar / PubMed"] --> B["Ingestion Layer<br/>connectors + scheduler"]
    B --> C["Normalization Layer<br/>dedupe / metadata merge / source scoring"]
    C --> D["Storage Layer<br/>Postgres + pgvector + Object Storage + Redis"]
    D --> E["Processing Layer<br/>PDF fetch / parse / chunk / enrich"]
    E --> F["Agent Layer<br/>summarize / extract / compare / classify"]
    F --> G["Delivery Layer<br/>API / Web UI / Digest / Search / Alert"]
```

## 4. 核心模块

### 4.1 Source Connectors

职责：

1. 对接外部论文源。
2. 拉取增量元数据。
3. 获取 PDF、补充 DOI、作者、机构、引用信息。

建议首批接入：

1. `arXiv`：预印本监控主入口。
2. `OpenAlex`：补充作者、机构、领域、引用关系。
3. `Crossref`：DOI 与出版信息补齐。
4. `Semantic Scholar`：补充摘要、引用、相似论文。
5. 可选垂直源：`PubMed`、`ACL Anthology`、`bioRxiv`、`SSRN`。

设计要求：

1. 每个 connector 统一实现 `fetch_updates()`、`fetch_detail()`、`fetch_pdf()`。
2. 每个 connector 输出统一的中间模型，避免上层依赖外部 API 字段。
3. 接口必须幂等，支持断点续跑和分页游标持久化。

### 4.2 Normalization & Dedup

职责：

1. 统一论文主键。
2. 合并多源元数据。
3. 去重与冲突解决。

主键策略建议：

1. 优先级：`doi > arxiv_id > openalex_id > normalized_title_hash`。
2. 同一论文允许多 source record，维护 source provenance。

冲突处理建议：

1. 标题、摘要、作者等字段按 source trust score 合并。
2. 原始字段保留到 `paper_source_records`，标准字段写入 `papers`。

### 4.3 Document Processing

职责：

1. 下载 PDF。
2. 提取正文、章节、参考文献、图表标题。
3. 生成分块结果，用于检索和分析。

处理阶段：

1. `pdf_fetch`：下载原始 PDF 到对象存储。
2. `pdf_parse`：抽取文本和结构化章节。
3. `chunking`：按章节 + token 上限切块。
4. `enrichment`：识别方法、实验设置、结论、局限性、数据集、代码链接。

实现建议：

1. 原始 PDF 不放数据库，放 S3 兼容对象存储，例如 MinIO。
2. 解析结果分两层存储：
   - 规范化结构放 Postgres。
   - 大文本块与 embedding 放向量索引。

### 4.4 Knowledge & Retrieval

职责：

1. 支持结构化检索。
2. 支持语义检索。
3. 支持相似论文发现与专题聚类。

建议方案：

1. `Postgres`：主业务库。
2. `pgvector`：首版直接使用，减少引入额外组件。
3. `Redis`：队列、缓存、幂等锁、限流。
4. `MinIO/S3`：PDF、原始响应、导出报告。

检索策略：

1. 结构化过滤：主题、作者、年份、来源、标签。
2. 语义召回：chunk embedding 检索。
3. 混合检索：metadata filter + vector search + rerank。

### 4.5 Agent Orchestrator

职责：

1. 编排多步分析任务。
2. 调用检索、摘要、比对、分类、报告生成工具。
3. 处理重试、超时、人工介入。

推荐模式：

1. 不要把所有逻辑塞进 prompt。
2. 用显式状态机或工作流来管理任务。
3. LLM 只负责需要语义理解的节点，流程控制由代码完成。

典型任务流：

1. `paper_ingest_workflow`
   - 拉取元数据
   - 去重合并
   - 下载 PDF
   - 解析文本
   - 建 chunk
   - 写入索引

2. `paper_analysis_workflow`
   - 读取论文结构
   - 生成短摘要和长摘要
   - 提取创新点、方法、实验、局限性
   - 生成标签
   - 关联相似论文

3. `topic_digest_workflow`
   - 按主题检索近 N 天论文
   - 排序与去重
   - 生成日报/周报
   - 推送到 Web、邮箱或知识库

### 4.6 Delivery Layer

职责：

1. 提供统一 API。
2. 提供阅读与搜索界面。
3. 输出日报、收藏夹、专题页面。

建议能力：

1. 论文搜索页。
2. 论文详情页：摘要、章节导航、核心结论、相似论文。
3. Topic 订阅页。
4. Digest 页面。
5. 管理后台：connector 状态、任务状态、失败重试。

## 5. 推荐技术栈

### 5.1 后端

推荐：`Python`

原因：

1. 学术抓取、PDF 解析、NLP、embedding、LLM 工具链都更成熟。
2. worker、爬虫、数据清洗、agent orchestration 都适合 Python。

具体建议：

1. `FastAPI`：HTTP API。
2. `SQLAlchemy + Alembic`：ORM 与迁移。
3. `Pydantic`：输入输出模型。
4. `Redis`：缓存、锁、队列辅助。
5. `Celery` 或 `Temporal`：
   - MVP：`Celery` 足够。
   - 生产：如果多阶段工作流很多，升级到 `Temporal`。

### 5.2 抓取

建议：

1. API 型源优先走官方 API。
2. HTML 页面抓取作为补充，不作为主链路依赖。
3. 统一通过 connector 层屏蔽 source 差异。

工具建议：

1. `httpx`：HTTP 客户端。
2. `tenacity`：重试。
3. `selectolax` 或 `BeautifulSoup`：HTML 解析。

### 5.3 PDF 与文本处理

建议：

1. 先做稳定文本抽取，不要一开始就做复杂版面恢复。
2. 表格、公式、图像理解放到二期。

处理组件建议：

1. 文本抽取：可插拔 parser 接口。
2. chunking：按章节和 token 双约束切分。
3. section tagging：规则 + LLM 混合。

### 5.4 前端

推荐：

1. `Next.js`
2. `TypeScript`
3. `Tailwind CSS`

原因：

1. 搜索、详情、订阅、管理台都适合 SSR + API 的组合。
2. 与 FastAPI 前后端分离边界清晰。

## 6. 数据模型

建议的核心表：

1. `papers`
   - 标准化后的论文主记录。

2. `paper_source_records`
   - 不同来源的原始元数据快照。

3. `paper_files`
   - PDF、补充材料、源码链接。

4. `paper_sections`
   - 章节级结构化内容。

5. `paper_chunks`
   - 检索分块与 embedding 引用。

6. `paper_entities`
   - 作者、机构、数据集、方法、任务、领域标签。

7. `paper_analysis_runs`
   - 每次分析任务的输入、模型版本、输出状态。

8. `paper_insights`
   - 摘要、创新点、局限性、实验结论等结构化结果。

9. `topics`
   - 用户定义的主题，例如 `video generation`、`multimodal reasoning`。

10. `topic_subscriptions`
    - 订阅规则、推送频率、过滤条件。

11. `workflow_runs`
    - 任务编排执行记录。

## 7. 关键数据流

### 7.1 抓取流

1. scheduler 触发 connector。
2. connector 拉取增量元数据。
3. normalization 做去重与合并。
4. 写入 `papers` 与 `paper_source_records`。
5. 投递 `pdf_fetch` 任务。

### 7.2 解析流

1. worker 下载 PDF 到对象存储。
2. parser 提取章节、正文、参考文献。
3. chunker 生成检索块。
4. embedding worker 生成向量。
5. 写入 `paper_sections`、`paper_chunks`、vector index。

### 7.3 分析流

1. analysis worker 拉取论文元数据 + chunk。
2. LLM 生成摘要、方法拆解、贡献点、局限性。
3. 校验器做结构校验和长度约束。
4. 写入 `paper_insights` 与 `paper_analysis_runs`。

### 7.4 交付流

1. 用户查询主题或论文。
2. API 做 metadata filter + vector recall。
3. rerank 后返回搜索结果。
4. digest worker 定期生成主题报告。

## 8. Agent 能力边界

建议拆成以下工具，而不是做一个“大一统 agent”：

1. `search_papers`
2. `fetch_paper_detail`
3. `get_paper_chunks`
4. `find_related_papers`
5. `summarize_paper`
6. `extract_contributions`
7. `extract_limitations`
8. `compare_papers`
9. `generate_topic_digest`
10. `subscribe_topic`

原则：

1. 工具要窄而稳。
2. agent 负责任务选择，不直接操作底层数据库。
3. 所有外部副作用都通过 service 层完成。

## 9. 非功能设计

### 9.1 幂等性

1. 同一 source record 重复抓取不能产生重复 paper。
2. 同一 PDF 重复分析要能识别缓存命中。
3. 每个 workflow step 要有唯一幂等 key。

### 9.2 可观测性

1. 每个任务带 trace id。
2. 记录 source latency、解析失败率、LLM 成本、平均 token 消耗。
3. 区分 `抓取失败`、`PDF 不可读`、`解析失败`、`模型失败`。

### 9.3 成本控制

1. 摘要类任务可分层：
   - 基础摘要使用低成本模型。
   - 深度分析只对收藏论文或高分论文触发。
2. 先做 chunk 级缓存和 analysis result 缓存。

### 9.4 合规与风控

1. 优先使用官方 API 和开放源。
2. 记录抓取来源和版权状态。
3. 限制 HTML 抓取频率，避免把站点封掉。

## 10. 推荐项目目录

```text
keep-reading/
  docs/
    technical-architecture.md
  backend/
    app/
      api/
      core/
      db/
      models/
      schemas/
      services/
      connectors/
      workflows/
      agents/
      tasks/
      parsers/
      retrieval/
    migrations/
    tests/
  frontend/
    src/
      app/
      components/
      features/
      lib/
  infra/
    docker/
    compose/
    migrations/
  scripts/
```

## 11. 推荐迭代顺序

### Phase 1: MVP

目标：跑通从论文源到摘要页面的最短链路。

范围：

1. 接入 `arXiv + OpenAlex`。
2. 保存 metadata + PDF。
3. 完成 PDF 文本抽取和 chunking。
4. 完成摘要、创新点、局限性抽取。
5. 提供搜索 API 和简单详情页。

### Phase 2: 检索与订阅

范围：

1. 增加语义检索和相似论文推荐。
2. 加入 topic subscription。
3. 生成日报/周报。

### Phase 3: 深度分析

范围：

1. 多篇论文对比。
2. 研究脉络聚类。
3. 自动综述草稿。
4. 数据集、方法、指标的结构化知识图谱。

## 12. 当前建议

如果你要尽快开工，建议不要先做“通用自主 agent”，而是先做以下最小闭环：

1. `抓取`：arXiv / OpenAlex。
2. `存储`：Postgres + pgvector + MinIO + Redis。
3. `后端`：FastAPI。
4. `任务`：Celery。
5. `前端`：Next.js。
6. `Agent`：只封装为一组可编排工具，不做自由自治。

这条路线的优点是：

1. 能快速跑出可验证结果。
2. 后续扩展到更多 source 和更复杂分析时不需要推倒重来。
3. 架构复杂度和早期团队规模匹配。
