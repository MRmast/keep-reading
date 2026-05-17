"""Agent 状态机"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable

from infrastructure.logging import get_logger

_logger = get_logger(__name__)


class AgentState(str, Enum):
    IDLE = "idle"
    INITIALIZING = "initializing"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    DESTROYED = "destroyed"


@dataclass
class StateTransition:
    from_state: AgentState
    to_state: AgentState
    action: str


class AgentStateMachine:
    """Agent 状态机：管理 Agent 状态流转"""

    VALID_TRANSITIONS: dict[tuple[AgentState, AgentState], bool] = {
        (AgentState.IDLE, AgentState.INITIALIZING): True,
        (AgentState.INITIALIZING, AgentState.RUNNING): True,
        (AgentState.RUNNING, AgentState.PAUSED): True,
        (AgentState.RUNNING, AgentState.COMPLETED): True,
        (AgentState.RUNNING, AgentState.FAILED): True,
        (AgentState.PAUSED, AgentState.RUNNING): True,
        (AgentState.PAUSED, AgentState.DESTROYED): True,
        (AgentState.COMPLETED, AgentState.DESTROYED): True,
        (AgentState.FAILED, AgentState.DESTROYED): True,
        (AgentState.IDLE, AgentState.DESTROYED): True,
    }

    def __init__(self):
        self._state = AgentState.IDLE
        self._transitions: list[StateTransition] = []
        self._listeners: list[Callable] = []

    @property
    def state(self) -> AgentState:
        return self._state

    def can_transition(self, to_state: AgentState) -> bool:
        return self.VALID_TRANSITIONS.get((self._state, to_state), False)

    def transition(self, to_state: AgentState, action: str = "") -> bool:
        if not self.can_transition(to_state):
            raise ValueError(f"Invalid transition: {self._state} -> {to_state}")

        old_state = self._state
        self._state = to_state

        transition = StateTransition(from_state=old_state, to_state=to_state, action=action)
        self._transitions.append(transition)

        for listener in self._listeners:
            listener(old_state, to_state, action)

        _logger.info("[StateMachine] %s -> %s (%s)", old_state.value, to_state.value, action)
        return True

    def add_listener(self, listener: Callable) -> None:
        self._listeners.append(listener)

    def get_history(self) -> list[StateTransition]:
        return self._transitions.copy()
