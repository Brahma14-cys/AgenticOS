"""
AgenticOS
Standard Agent Message

Author : Hema Shri
Day 3

All communication between agents must use AgentMessage.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional
import uuid
import json


@dataclass(slots=True)
class AgentMessage:
    """
    Standard communication object exchanged between agents.
    """

    source: str
    destination: str
    event: str
    payload: Dict[str, Any] = field(default_factory=dict)

    message_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    correlation_id: Optional[str] = None

    reply_to: Optional[str] = None

    priority: int = 5

    timestamp: str = field(
        default_factory=lambda:
        datetime.now(timezone.utc).isoformat()
    )

    ttl: int = 30

    metadata: Dict[str, Any] = field(default_factory=dict)

    # --------------------------------------------------
    # Serialization
    # --------------------------------------------------

    def to_dict(self) -> Dict[str, Any]:

        return {

            "message_id": self.message_id,

            "correlation_id": self.correlation_id,

            "source": self.source,

            "destination": self.destination,

            "event": self.event,

            "payload": self.payload,

            "reply_to": self.reply_to,

            "priority": self.priority,

            "timestamp": self.timestamp,

            "ttl": self.ttl,

            "metadata": self.metadata,
        }

    def to_json(self) -> str:

        return json.dumps(
            self.to_dict(),
            indent=4
        )

    # --------------------------------------------------
    # Deserialization
    # --------------------------------------------------

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentMessage":

        return cls(

            message_id=data.get("message_id"),

            correlation_id=data.get("correlation_id"),

            source=data["source"],

            destination=data["destination"],

            event=data["event"],

            payload=data.get("payload", {}),

            reply_to=data.get("reply_to"),

            priority=data.get("priority", 5),

            timestamp=data.get("timestamp"),

            ttl=data.get("ttl", 30),

            metadata=data.get("metadata", {})
        )

    @classmethod
    def from_json(cls, text: str) -> "AgentMessage":

        return cls.from_dict(
            json.loads(text)
        )

    # --------------------------------------------------
    # Helper Methods
    # --------------------------------------------------

    def create_reply(
        self,
        sender: str,
        event: str,
        payload: Dict[str, Any]
    ) -> "AgentMessage":

        """
        Creates a reply preserving correlation ID.
        """

        return AgentMessage(

            source=sender,

            destination=self.source,

            event=event,

            payload=payload,

            correlation_id=self.message_id,

            reply_to=self.source
        )

    def is_expired(self) -> bool:

        created = datetime.fromisoformat(
            self.timestamp
        )

        age = (
            datetime.now(timezone.utc) - created
        ).total_seconds()

        return age > self.ttl

    def __str__(self) -> str:

        return (
            f"<AgentMessage "
            f"{self.event} "
            f"{self.source}->{self.destination}>"
        )