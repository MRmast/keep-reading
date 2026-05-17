-- Scheduled tasks table
CREATE TABLE IF NOT EXISTS scheduled_tasks (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    task_type TEXT NOT NULL,
    schedule_type TEXT NOT NULL,
    schedule_config TEXT DEFAULT '{}',
    payload TEXT DEFAULT '{}',
    enabled INTEGER DEFAULT 1,
    run_count INTEGER DEFAULT 0,
    error_count INTEGER DEFAULT 0,
    last_run REAL DEFAULT 0,
    next_run REAL DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    timeout INTEGER DEFAULT 300,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_scheduled_tasks_enabled ON scheduled_tasks(enabled);
CREATE INDEX IF NOT EXISTS idx_scheduled_tasks_next_run ON scheduled_tasks(next_run);
