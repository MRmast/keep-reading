-- Execution Trace table for failure analysis
CREATE TABLE IF NOT EXISTS execution_traces (
    id TEXT PRIMARY KEY,
    agent_id TEXT NOT NULL,
    agent_type TEXT NOT NULL,
    task TEXT,
    status TEXT NOT NULL DEFAULT 'failed',
    error_type TEXT,
    error_message TEXT,
    stack_trace TEXT,
    start_time REAL,
    end_time REAL,
    params TEXT DEFAULT '{}',
    result TEXT DEFAULT '{}',
    metadata TEXT DEFAULT '{}',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_traces_agent_id ON execution_traces(agent_id);
CREATE INDEX IF NOT EXISTS idx_traces_agent_type ON execution_traces(agent_type);
CREATE INDEX IF NOT EXISTS idx_traces_status ON execution_traces(status);
CREATE INDEX IF NOT EXISTS idx_traces_start_time ON execution_traces(start_time);
