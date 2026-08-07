"""
events.py
Event and data contracts for the Memory Agent.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class EventType(Enum):
    """Events the Memory Agent can emit or consume on the Agent Bus."""

    MEMORY_SAVE_REQUESTED = "MEMORY_SAVE_REQUESTED"
    MEMORY_SAVED = "MEMORY_SAVED"
    MEMORY_RETRIEVED = "MEMORY_RETRIEVED"
    MEMORY_NOT_FOUND = "MEMORY_NOT_FOUND"
    MEMORY_UPDATED = "MEMORY_UPDATED"
    MEMORY_DELETED = "MEMORY_DELETED"
    MEMORY_SEARCHED = "MEMORY_SEARCHED"
    MEMORY_CLEARED = "MEMORY_CLEARED"
    AGENT_STARTED = "AGENT_STARTED"
    AGENT_STOPPED = "AGENT_STOPPED"
    AGENT_HEALTH_CHECK = "AGENT_HEALTH_CHECK"


@dataclass
class AgentEvent:
    """Envelope for any message travelling on the Agent Bus."""

    event_type: EventType
    source_agent: str
    payload: Dict[str, Any] = field(default_factory=dict)
    target_agent: Optional[str] = None
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the event to a plain dict for transport over the Agent Bus."""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "source_agent": self.source_agent,
            "target_agent": self.target_agent,
            "timestamp": self.timestamp,
            "payload": self.payload,
        }


@dataclass
class HistoryEntry:
    """
    One processed command, in the exact format required by the project spec:
    {"timestamp": "", "command": "", "intent": "", "response": ""}
    """

    timestamp: str
    command: str
    intent: str
    response: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "timestamp": self.timestamp,
            "command": self.command,
            "intent": self.intent,
            "response": self.response,
        }

    @staticmethod
    def from_dict(data: Dict[str, str]) -> "HistoryEntry":
        return HistoryEntry(
            timestamp=data.get("timestamp", ""),
            command=data.get("command", ""),
            intent=data.get("intent", ""),
            response=data.get("response", ""),
        )


@dataclass
class FactEntry:
    """A single remembered key/value fact, e.g. key='name', value='Hema'."""

    key: str
    value: str
    timestamp: str
    source_command: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "key": self.key,
            "value": self.value,
            "timestamp": self.timestamp,
            "source_command": self.source_command,
        }

    @staticmethod
    def from_dict(data: Dict[str, str]) -> "FactEntry":
        return FactEntry(
            key=data.get("key", ""),
            value=data.get("value", ""),
            timestamp=data.get("timestamp", ""),
            source_command=data.get("source_command", ""),
        )
