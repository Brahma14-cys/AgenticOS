"""
events.py
Event and data contracts for the Security Agent.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class EventType(Enum):
    """Events the Security Agent can emit or consume on the Agent Bus."""

    COMMAND_AUTHORIZED = "COMMAND_AUTHORIZED"
    COMMAND_BLOCKED = "COMMAND_BLOCKED"
    SUSPICIOUS_PATTERN_DETECTED = "SUSPICIOUS_PATTERN_DETECTED"
    AUDIT_LOGGED = "AUDIT_LOGGED"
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
class AuditRecord:
    """One authorization decision, persisted for later review."""

    timestamp: str
    command: str
    intent: str
    decision: str  # "ALLOWED" or "BLOCKED"
    reason: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "timestamp": self.timestamp,
            "command": self.command,
            "intent": self.intent,
            "decision": self.decision,
            "reason": self.reason,
        }

    @staticmethod
    def from_dict(data: Dict[str, str]) -> "AuditRecord":
        return AuditRecord(
            timestamp=data.get("timestamp", ""),
            command=data.get("command", ""),
            intent=data.get("intent", ""),
            decision=data.get("decision", ""),
            reason=data.get("reason", ""),
        )
