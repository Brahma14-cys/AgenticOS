"""
api.py
Public API surface of the Memory Agent.

Wraps the MemoryManager and exposes methods intended to be called
directly or triggered by AgentMessage events.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional, Any

from source.agents.common.base_agent import BaseAgent
from source.agents.common.message import AgentMessage
from source.agents.common.events import MemoryEvents, Status

from .config import AgentConfig, DEFAULT_CONFIG, configure_logging
from .events import AgentEvent, EventType
from .tasks import MemoryManager, MemoryNotFoundError


@dataclass
class AgentStatus:
    """Runtime status / health snapshot of the Memory Agent."""

    agent_name: str
    version: str
    is_running: bool = False
    facts_stored: int = 0
    history_length: int = 0

    def as_dict(self) -> Dict[str, object]:
        return {
            "agent_name": self.agent_name,
            "version": self.version,
            "is_running": self.is_running,
            "facts_stored": self.facts_stored,
            "history_length": self.history_length,
        }


class MemoryAgent(BaseAgent):
    """Memory Agent implementing BaseAgent."""

    def __init__(
        self,
        config: AgentConfig = DEFAULT_CONFIG,
        logger: Optional[logging.Logger] = None,
        bus: Any = None
    ) -> None:
        super().__init__(name="memory_agent", bus=bus)
        self.config = config
        if logger:
            self.logger = logger
        self.manager = MemoryManager(config, self.logger)
        self.status = AgentStatus(agent_name=config.agent_name, version=config.agent_version)
        self._event_log: List[AgentEvent] = []
        self._refresh_status()

    # -- lifecycle -------------------------------------------------------------

    def start(self) -> None:
        super().start()
        self.status.is_running = True
        self._emit(EventType.AGENT_STARTED, {"message": "Memory Agent online"})
        self.logger.info("Memory Agent started (version=%s)", self.config.agent_version)

    def stop(self) -> None:
        self.status.is_running = False
        self._emit(EventType.AGENT_STOPPED, {"message": "Memory Agent offline"})
        self.logger.info("Memory Agent stopped")
        super().stop()

    def health_check(self) -> Dict[str, object]:
        self._refresh_status()
        self._emit(EventType.AGENT_HEALTH_CHECK, self.status.as_dict())
        return self.status.as_dict()

    # -- BaseAgent override ---------------------------------------------------

    def handle_message(self, message: AgentMessage) -> None:
        """Handle incoming Memory Event messages from the bus."""
        event = message.event
        payload = message.payload
        reply_event = None
        reply_payload: Dict[str, Any] = {}

        try:
            if event == MemoryEvents.SAVE:
                if payload.get("log_only"):
                    self.log_command(
                        str(payload.get("command", "")),
                        str(payload.get("intent", "")),
                        str(payload.get("response", ""))
                    )
                    reply_event = MemoryEvents.SAVED
                    reply_payload = {"status": Status.SUCCESS}
                else:
                    key = str(payload.get("key", ""))
                    value = str(payload.get("value", ""))
                    command = str(payload.get("command", ""))
                    response_str = self.remember(key, value, command)
                    reply_event = MemoryEvents.SAVED
                    reply_payload = {"status": Status.SUCCESS, "key": key, "value": value, "response": response_str}

            elif event == MemoryEvents.READ:
                key = str(payload.get("key", ""))
                try:
                    val = self.recall_value(key)
                    reply_event = MemoryEvents.RESULT
                    reply_payload = {"status": Status.SUCCESS, "key": key, "value": val}
                except MemoryNotFoundError:
                    reply_event = MemoryEvents.RESULT
                    reply_payload = {"status": Status.FAILED, "key": key, "error": "Not found"}

            elif event == MemoryEvents.UPDATE:
                key = str(payload.get("key", ""))
                value = str(payload.get("value", ""))
                response_str = self.update_value(key, value)
                reply_event = MemoryEvents.UPDATED
                reply_payload = {"status": Status.SUCCESS, "key": key, "value": value, "response": response_str}

            elif event == MemoryEvents.DELETE:
                key = str(payload.get("key", ""))
                response_str = self.delete_value(key)
                reply_event = MemoryEvents.DELETED
                reply_payload = {"status": Status.SUCCESS, "key": key, "response": response_str}

            elif event == MemoryEvents.SEARCH:
                query = str(payload.get("query", ""))
                results = self.search_memory(query)
                reply_event = MemoryEvents.RESULT
                reply_payload = {"status": Status.SUCCESS, "query": query, "results": results}

            elif event == MemoryEvents.CLEAR:
                response_str = self.clear_memory()
                reply_event = MemoryEvents.DELETED
                reply_payload = {"status": Status.SUCCESS, "response": response_str}

        except Exception as exc:
            self.logger.exception(exc)
            reply_event = MemoryEvents.RESULT
            reply_payload = {"status": Status.FAILED, "error": str(exc)}

        if reply_event and self.bus:
            reply = message.create_reply(sender=self.name, event=reply_event, payload=reply_payload)
            self.bus.publish(reply)

    # -- core capability: remember / recall --------------------------------------

    def remember(self, key: str, value: str, source_command: str = "") -> str:
        """Store a fact. Returns a human-readable confirmation string."""
        self.manager.save_memory(key, value, source_command)
        self._emit(EventType.MEMORY_SAVED, {"key": key, "value": value})
        self._refresh_status()
        return f"Stored successfully. ({key} = {value})"

    def recall_value(self, key: str) -> str:
        """Retrieve a fact's value. Raises MemoryNotFoundError if absent."""
        try:
            entry = self.manager.recall(key)
        except MemoryNotFoundError:
            self._emit(EventType.MEMORY_NOT_FOUND, {"key": key})
            raise
        self._emit(EventType.MEMORY_RETRIEVED, {"key": key, "value": entry.value})
        return entry.value

    def update_value(self, key: str, value: str) -> str:
        entry = self.manager.update(key, value)
        self._emit(EventType.MEMORY_UPDATED, {"key": key, "value": value})
        return f"Updated successfully. ({key} = {entry.value})"

    def delete_value(self, key: str) -> str:
        self.manager.delete(key)
        self._emit(EventType.MEMORY_DELETED, {"key": key})
        self._refresh_status()
        return f"Deleted memory for '{key}'."

    def search_memory(self, query: str) -> Dict[str, List[Dict[str, str]]]:
        results = self.manager.search(query)
        hit_count = len(results["facts"]) + len(results["history"])
        self._emit(EventType.MEMORY_SEARCHED, {"query": query, "hit_count": hit_count})
        return results

    def clear_memory(self) -> str:
        self.manager.clear()
        self._emit(EventType.MEMORY_CLEARED, {})
        self._refresh_status()
        return "Memory cleared."

    def get_all_memory(self) -> Dict[str, List[Dict[str, str]]]:
        return self.manager.get_all()

    def log_command(self, command: str, intent: str, response: str) -> None:
        """Record a processed command in the conversation history log."""
        self.manager.log_command(command, intent, response)
        self._refresh_status()

    # -- Agent Bus entry point (Day 2+) -----------------------------------------

    def handle_event(self, event: AgentEvent) -> Optional[AgentEvent]:
        """Dispatch an incoming Agent Bus event to the right memory operation."""
        if event.event_type is not EventType.MEMORY_SAVE_REQUESTED:
            self.logger.debug("Ignoring unsupported event type: %s", event.event_type)
            return None

        key = str(event.payload.get("key", ""))
        value = str(event.payload.get("value", ""))
        response = self.remember(key, value, source_command=str(event.payload.get("command", "")))
        return AgentEvent(
            event_type=EventType.MEMORY_SAVED,
            source_agent=self.config.agent_id,
            target_agent=event.source_agent,
            payload={"key": key, "value": value, "response": response},
        )

    # -- internal ----------------------------------------------------------------

    def _emit(self, event_type: EventType, payload: Dict[str, object]) -> AgentEvent:
        event = AgentEvent(event_type=event_type, source_agent=self.config.agent_id, payload=payload)
        self._event_log.append(event)
        return event

    def _refresh_status(self) -> None:
        snapshot = self.manager.get_all()
        self.status.facts_stored = len(snapshot["facts"])
        self.status.history_length = len(snapshot["history"])

    def get_event_log(self) -> List[AgentEvent]:
        return list(self._event_log)


# Maintain backward compatibility
MemoryAgentAPI = MemoryAgent
