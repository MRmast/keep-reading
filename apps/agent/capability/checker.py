"""Capability Checker - 能力检查器"""
from capability.registry import CapabilityRegistry


class CapabilityChecker:
    """能力检查器：检查 Agent 是否有权限执行操作"""

    def __init__(self):
        self._registry = CapabilityRegistry()

    def check(self, agent_capabilities: list[str], required: str) -> bool:
        """检查 Agent 是否拥有指定能力"""
        if required not in self._registry.CAPABILITIES:
            return False
        return required in agent_capabilities

    def require(self, agent_capabilities: list[str], required: str) -> None:
        """要求 Agent 拥有指定能力，否则抛出异常"""
        if not self.check(agent_capabilities, required):
            raise PermissionError(f"Agent lacks required capability: {required}")

    def check_any(self, agent_capabilities: list[str], required_list: list[str]) -> bool:
        """检查 Agent 是否拥有任意一个指定能力"""
        return any(self.check(agent_capabilities, req) for req in required_list)

    def check_all(self, agent_capabilities: list[str], required_list: list[str]) -> bool:
        """检查 Agent 是否拥有所有指定能力"""
        return all(self.check(agent_capabilities, req) for req in required_list)
