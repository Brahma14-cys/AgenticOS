"""
api.py
Public API surface of the Security Agent.

Wraps the SecurityManager and exposes methods intended to be called directly
or triggered by AgentMessage events.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional, Any

from source.agents.common.base_agent import BaseAgent
from source.agents.common.message import AgentMessage
from source.agents.common.events import SecurityEvents, Status

from .config import AgentConfig, DEFAULT_CONFIG, configure_logging
from .events import AgentEvent, EventType
from .tasks import AuthorizationResult, SecurityAgentError, SecurityManager


@dataclass
class AgentStatus:
    """Runtime status / health snapshot of the Security Agent."""

    agent_name: str
    version: str
    is_running: bool = False
    commands_reviewed: int = 0
    commands_blocked: int = 0

    def as_dict(self) -> Dict[str, object]:
        return {
            "agent_name": self.agent_name,
            "version": self.version,
            "is_running": self.is_running,
            "commands_reviewed": self.commands_reviewed,
            "commands_blocked": self.commands_blocked,
        }


class SecurityAgent(BaseAgent):
    """Security Agent implementing BaseAgent."""

    def __init__(
        self,
        config: AgentConfig = DEFAULT_CONFIG,
        logger: Optional[logging.Logger] = None,
        bus: Any = None
    ) -> None:
        super().__init__(name="security_agent", bus=bus)
        self.config = config
        if logger:
            self.logger = logger
        self.manager = SecurityManager(config, self.logger)
        self.status = AgentStatus(agent_name=config.agent_name, version=config.agent_version)
        self._event_log: List[AgentEvent] = []

    # -- lifecycle -------------------------------------------------------------

    def start(self) -> None:
        super().start()
        self.status.is_running = True
        self._emit(EventType.AGENT_STARTED, {"message": "Security Agent online"})
        self.logger.info("Security Agent started (version=%s)", self.config.agent_version)

    def stop(self) -> None:
        self.status.is_running = False
        self._emit(EventType.AGENT_STOPPED, {"message": "Security Agent offline"})
        self.logger.info("Security Agent stopped")
        super().stop()

    def health_check(self) -> Dict[str, object]:
        self.status.commands_blocked = self.manager.get_blocked_count()
        self._emit(EventType.AGENT_HEALTH_CHECK, self.status.as_dict())
        return self.status.as_dict()

    # -- BaseAgent override ---------------------------------------------------

    def handle_message(self, message: AgentMessage) -> None:
        """Handle incoming Security Event messages from the bus."""
        event = message.event
        payload = message.payload
        reply_event = SecurityEvents.RESULT
        reply_payload: Dict[str, Any] = {}

        try:
            if event == SecurityEvents.SCAN:
                raw_text = str(payload.get("raw_text", ""))
                intent = str(payload.get("intent", ""))
                auth_res = self.authorize(raw_text, intent)
                reply_payload = {
                    "status": Status.SUCCESS,
                    "allowed": auth_res.allowed,
                    "reason": auth_res.reason
                }

            elif event == SecurityEvents.FIREWALL_STATUS:
                reply_payload = {"status": Status.SUCCESS, "firewall": "active"}

            elif event == SecurityEvents.PROCESS_SCAN:
                reply_payload = {"status": Status.SUCCESS, "threats_found": 0}

            elif event == SecurityEvents.LOGIN_EVENTS:
                reply_payload = {"status": Status.SUCCESS, "logins": []}

        except Exception as exc:
            self.logger.error("Security Agent processing error: %s", exc)
            reply_payload = {"status": Status.FAILED, "error": str(exc)}

        if reply_event and self.bus:
            reply = message.create_reply(sender=self.name, event=reply_event, payload=reply_payload)
            self.bus.publish(reply)

    # -- core capability ---------------------------------------------------------

    def authorize(self, raw_text: str, intent: str) -> AuthorizationResult:
        """
        Review a classified command before it executes. Returns an
        AuthorizationResult.
        """
        result = self.manager.authorize(raw_text, intent)
        self.status.commands_reviewed += 1
        if not result.allowed:
            self.status.commands_blocked += 1
            self._emit(EventType.COMMAND_BLOCKED, {"command": raw_text, "intent": intent, "reason": result.reason})
        else:
            self._emit(EventType.COMMAND_AUTHORIZED, {"command": raw_text, "intent": intent, "reason": result.reason})
        return result

    def get_audit_log(self) -> List[Dict[str, str]]:
        return [record.to_dict() for record in self.manager.get_audit_log()]

    # -- Agent Bus entry point (Day 2+) -----------------------------------------

    def handle_event(self, event: AgentEvent) -> Optional[AgentEvent]:
        """Placeholder dispatcher; wired up fully once Module 5 defines the
        Security Agent's bus-facing event contract."""
        self.logger.debug("Received bus event: %s", event.event_type)
        return None

    # -- internal ------------------------------------------------------------------

    def _emit(self, event_type: EventType, payload: Dict[str, object]) -> AgentEvent:
        event = AgentEvent(event_type=event_type, source_agent=self.config.agent_id, payload=payload)
        self._event_log.append(event)
        return event

    def get_event_log(self) -> List[AgentEvent]:
        return list(self._event_log)


# Maintain backward compatibility
SecurityAgentAPI = SecurityAgent
