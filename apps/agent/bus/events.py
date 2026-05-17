"""Agent Bus 事件定义"""
from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentEvent:
    """Agent 事件基类"""
    type: str
    source: str = ""  # 来源 Agent ID
    data: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=lambda: __import__("time").time())


# 论文相关事件
class PaperEvents:
    CRAWLED = "paper.crawled"
    ANALYZED = "paper.analyzed"
    TRANSLATED = "paper.translated"
    READ_STARTED = "paper.read_started"
    READ_COMPLETED = "paper.read_completed"
    NOTE_ADDED = "paper.note_added"
    HIGHLIGHT_ADDED = "paper.highlight_added"


# 任务相关事件
class TaskEvents:
    CREATED = "task.created"
    STARTED = "task.started"
    PROGRESS = "task.progress"
    COMPLETED = "task.completed"
    FAILED = "task.failed"


# Agent 相关事件
class AgentEvents:
    SPAWNED = "agent.spawned"
    DESTROYED = "agent.destroyed"
    PAUSED = "agent.paused"
    RESUMED = "agent.resumed"
    ERROR = "agent.error"


# 系统事件
class SystemEvents:
    HEALTH_CHECK = "system.health_check"
    ERROR = "system.error"
