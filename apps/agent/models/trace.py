"""Execution Trace Model"""
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ExecutionTrace:
    """Agent 执行轨迹记录"""
    trace_id: str
    agent_id: str
    agent_type: str
    task: str
    status: str  # "success" | "failed"
    error_type: str = ""
    error_message: str = ""
    stack_trace: str = ""
    start_time: float = 0.0
    end_time: float = 0.0
    params: dict = field(default_factory=dict)
    result: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)
