"""
events.py
Event and message contracts for the Intent Agent.

These structures define what the Agent Bus (Module 5) will route between
agents starting Day 2. Keeping them here, separate from parsing (tasks.py)
and orchestration (api.py), lets other agents import just the contracts
they need without pulling in parsing logic.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class EventType(Enum):
    """Events the Intent Agent can emit or consume on the Agent Bus."""

    INTENT_RECEIVED = "INTENT_RECEIVED"
    INTENT_RESOLVED = "INTENT_RESOLVED"
    INTENT_FAILED = "INTENT_FAILED"
    AGENT_STARTED = "AGENT_STARTED"
    AGENT_STOPPED = "AGENT_STOPPED"
    AGENT_HEALTH_CHECK = "AGENT_HEALTH_CHECK"
    COMMAND_FORWARDED = "COMMAND_FORWARDED"  # e.g. handed off to Application Agent


class IntentType(Enum):
    """Structured intents the Intent Agent can classify a raw command into."""

    OPEN_APPLICATION = "OPEN_APPLICATION"
    CLOSE_APPLICATION = "CLOSE_APPLICATION"
    OPEN_FILE = "OPEN_FILE"
    DETECT_HARDWARE = "DETECT_HARDWARE"
    GET_CPU_USAGE = "GET_CPU_USAGE"
    GET_MEMORY_USAGE = "GET_MEMORY_USAGE"
    GET_DISK_USAGE = "GET_DISK_USAGE"
    GET_NETWORK_STATUS = "GET_NETWORK_STATUS"
    SYSTEM_SHUTDOWN = "SYSTEM_SHUTDOWN"
    SYSTEM_RESTART = "SYSTEM_RESTART"

    # Day 2 - routed to the Memory Agent
    REMEMBER_FACT = "REMEMBER_FACT"
    RECALL_FACT = "RECALL_FACT"

    # Day 2 - routed to the File Agent
    CREATE_FILE = "CREATE_FILE"
    WRITE_FILE = "WRITE_FILE"
    READ_FILE = "READ_FILE"
    DELETE_FILE = "DELETE_FILE"
    RENAME_FILE = "RENAME_FILE"
    MOVE_FILE = "MOVE_FILE"
    COPY_FILE = "COPY_FILE"
    LIST_FILES = "LIST_FILES"
    SEARCH_FILE = "SEARCH_FILE"
    FILE_INFO = "FILE_INFO"

    UNKNOWN = "UNKNOWN"


@dataclass
class AgentEvent:
    """
    Envelope for any message travelling on the Agent Bus.

    `target_agent=None` means broadcast; otherwise the event is addressed
    to a specific agent (e.g. the Application Agent on Day 2+).
    """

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
