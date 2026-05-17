"""Capability Registry - 能力注册表"""
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Capability:
    """能力定义"""
    name: str
    description: str
    dangerous: bool = False


class CapabilityRegistry:
    """能力注册中心"""

    CAPABILITIES: dict[str, Capability] = {
        "file.read": Capability("file.read", "Read files from local filesystem"),
        "file.write": Capability("file.write", "Write files to local filesystem", dangerous=True),
        "file.delete": Capability("file.delete", "Delete files from local filesystem", dangerous=True),
        "net.http": Capability("net.http", "Make HTTP requests to external services"),
        "llm.call": Capability("llm.call", "Call LLM APIs for text generation"),
        "db.query": Capability("db.query", "Query database"),
        "db.write": Capability("db.write", "Write to database", dangerous=True),
        "tool.execute": Capability("tool.execute", "Execute registered tools"),
        "agent.spawn": Capability("agent.spawn", "Spawn new agent instances"),
        "agent.kill": Capability("agent.kill", "Kill agent instances"),
    }

    @classmethod
    def get(cls, name: str) -> Capability | None:
        return cls.CAPABILITIES.get(name)

    @classmethod
    def list_all(cls) -> list[Capability]:
        return list(cls.CAPABILITIES.values())

    @classmethod
    def validate(cls, capabilities: list[str]) -> list[str]:
        """验证能力列表，返回无效的能力名"""
        invalid = []
        for cap in capabilities:
            if cap not in cls.CAPABILITIES:
                invalid.append(cap)
        return invalid
