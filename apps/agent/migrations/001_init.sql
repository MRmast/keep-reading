-- 论文表
CREATE TABLE IF NOT EXISTS papers (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    source_id TEXT NOT NULL,
    title TEXT NOT NULL,
    authors TEXT DEFAULT '[]',
    abstract TEXT,
    published_at TEXT,
    pdf_url TEXT,
    source_url TEXT,
    categories TEXT DEFAULT '[]',
    tags TEXT DEFAULT '[]',
    metadata TEXT DEFAULT '{}',
    local_pdf_path TEXT,
    status TEXT DEFAULT 'pending',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_papers_source_id ON papers(source, source_id);
CREATE INDEX IF NOT EXISTS idx_papers_status ON papers(status);

-- 分析表
CREATE TABLE IF NOT EXISTS paper_analyses (
    id TEXT PRIMARY KEY,
    paper_id TEXT NOT NULL,
    summary TEXT,
    key_points TEXT DEFAULT '[]',
    methodology TEXT,
    conclusion TEXT,
    related_works TEXT DEFAULT '[]',
    quality_score REAL,
    raw_analysis TEXT DEFAULT '{}',
    model_used TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_analyses_paper_id ON paper_analyses(paper_id);

-- 翻译表
CREATE TABLE IF NOT EXISTS translations (
    id TEXT PRIMARY KEY,
    paper_id TEXT NOT NULL,
    section TEXT,
    original_text TEXT NOT NULL,
    translated_text TEXT,
    model_used TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_translations_paper_id ON translations(paper_id);

-- 收藏夹表
CREATE TABLE IF NOT EXISTS collections (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    color TEXT,
    user_id TEXT,
    created_at TEXT NOT NULL
);

-- 论文收藏夹关联
CREATE TABLE IF NOT EXISTS paper_collections (
    paper_id TEXT NOT NULL,
    collection_id TEXT NOT NULL,
    notes TEXT,
    PRIMARY KEY (paper_id, collection_id)
);

-- 笔记表
CREATE TABLE IF NOT EXISTS notes (
    id TEXT PRIMARY KEY,
    paper_id TEXT NOT NULL,
    user_id TEXT,
    content TEXT NOT NULL,
    page_number INTEGER,
    position TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_notes_paper_id ON notes(paper_id);

-- 高亮表
CREATE TABLE IF NOT EXISTS highlights (
    id TEXT PRIMARY KEY,
    paper_id TEXT NOT NULL,
    user_id TEXT,
    text TEXT NOT NULL,
    color TEXT DEFAULT '#FFD700',
    page_number INTEGER,
    position TEXT,
    note TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_highlights_paper_id ON highlights(paper_id);

-- 阅读进度表
CREATE TABLE IF NOT EXISTS reading_progress (
    id TEXT PRIMARY KEY,
    paper_id TEXT NOT NULL,
    user_id TEXT,
    current_page INTEGER DEFAULT 0,
    total_pages INTEGER DEFAULT 0,
    percentage REAL DEFAULT 0,
    last_read_at TEXT,
    UNIQUE(paper_id, user_id)
);

-- 任务表
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL,
    status TEXT DEFAULT 'pending',
    payload TEXT DEFAULT '{}',
    result TEXT DEFAULT '{}',
    error_message TEXT,
    progress INTEGER DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Agent 实例表
CREATE TABLE IF NOT EXISTS agent_instances (
    id TEXT PRIMARY KEY,
    agent_type TEXT NOT NULL,
    status TEXT DEFAULT 'idle',
    capabilities TEXT DEFAULT '[]',
    config TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
