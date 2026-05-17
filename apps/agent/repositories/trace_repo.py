"""Execution Trace Repository"""
from application.ports.repositories import ITraceRepository
import json
import time
import uuid

from core.storage import Storage
from models.trace import ExecutionTrace


class TraceRepository(ITraceRepository):
    """执行轨迹数据访问层"""

    def __init__(self, storage: Storage):
        self.storage = storage

    def create(self, trace: ExecutionTrace) -> str:
        sql = """
            INSERT INTO execution_traces (
                id, agent_id, agent_type, task, status,
                error_type, error_message, stack_trace,
                start_time, end_time, params, result, metadata
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        self.storage.execute(sql, (
            trace.trace_id or str(uuid.uuid4()),
            trace.agent_id,
            trace.agent_type,
            trace.task,
            trace.status,
            trace.error_type,
            trace.error_message,
            trace.stack_trace,
            trace.start_time,
            trace.end_time,
            json.dumps(trace.params, ensure_ascii=False),
            json.dumps(trace.result, ensure_ascii=False),
            json.dumps(trace.metadata, ensure_ascii=False),
        ))
        return trace.trace_id

    def get(self, trace_id: str) -> ExecutionTrace | None:
        row = self.storage.fetchone(
            "SELECT * FROM execution_traces WHERE id = ?", (trace_id,)
        )
        if not row:
            return None
        return self._to_model(row)

    def list_by_agent(self, agent_id: str, limit: int = 50) -> list[ExecutionTrace]:
        rows = self.storage.fetchall(
            "SELECT * FROM execution_traces WHERE agent_id = ? ORDER BY start_time DESC LIMIT ?",
            (agent_id, limit),
        )
        return [self._to_model(r) for r in rows]

    def list_by_type(self, agent_type: str, limit: int = 50) -> list[ExecutionTrace]:
        rows = self.storage.fetchall(
            "SELECT * FROM execution_traces WHERE agent_type = ? ORDER BY start_time DESC LIMIT ?",
            (agent_type, limit),
        )
        return [self._to_model(r) for r in rows]

    def list_failed(self, limit: int = 50) -> list[ExecutionTrace]:
        rows = self.storage.fetchall(
            "SELECT * FROM execution_traces WHERE status = 'failed' ORDER BY start_time DESC LIMIT ?",
            (limit,),
        )
        return [self._to_model(r) for r in rows]

    def list_recent(self, limit: int = 50) -> list[ExecutionTrace]:
        rows = self.storage.fetchall(
            "SELECT * FROM execution_traces ORDER BY start_time DESC LIMIT ?",
            (limit,),
        )
        return [self._to_model(r) for r in rows]

    def _to_model(self, row: dict) -> ExecutionTrace:
        return ExecutionTrace(
            trace_id=row.get("id", ""),
            agent_id=row.get("agent_id", ""),
            agent_type=row.get("agent_type", ""),
            task=row.get("task", ""),
            status=row.get("status", ""),
            error_type=row.get("error_type", ""),
            error_message=row.get("error_message", ""),
            stack_trace=row.get("stack_trace", ""),
            start_time=row.get("start_time", 0.0),
            end_time=row.get("end_time", 0.0),
            params=json.loads(row.get("params", "{}")),
            result=json.loads(row.get("result", "{}")),
            metadata=json.loads(row.get("metadata", "{}")),
        )
