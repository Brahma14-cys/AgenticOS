"""
api.py
Public API surface of the Application Agent.

Wraps the ApplicationManager and exposes methods intended to be called directly
or triggered by AgentMessage events.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional, Any

from source.agents.common.base_agent import BaseAgent
from source.agents.common.message import AgentMessage
from source.agents.common.events import ApplicationEvents, Status

from .config import AgentConfig, DEFAULT_CONFIG, configure_logging
from .events import AgentEvent, EventType
from .tasks import (
    ApplicationAgentError,
    ApplicationManager,
    ApplicationNotFoundError,
    ApplicationNotRunningError,
)


@dataclass
class AgentStatus:
    """Runtime status / health snapshot of the Application Agent."""

    agent_name: str
    version: str
    is_running: bool = False
    apps_launched: int = 0
    apps_running: int = 0
    last_error: Optional[str] = None

    def as_dict(self) -> Dict[str, object]:
        return {
            "agent_name": self.agent_name,
            "version": self.version,
            "is_running": self.is_running,
            "apps_launched": self.apps_launched,
            "apps_running": self.apps_running,
            "last_error": self.last_error,
        }


class ApplicationAgent(BaseAgent):
    """Application Agent implementing BaseAgent."""

    def __init__(
        self,
        config: AgentConfig = DEFAULT_CONFIG,
        logger: Optional[logging.Logger] = None,
        bus: Any = None
    ) -> None:
        super().__init__(name="application_agent", bus=bus)
        self.config = config
        if logger:
            self.logger = logger
        self.manager = ApplicationManager(config, self.logger)
        self.status = AgentStatus(agent_name=config.agent_name, version=config.agent_version)
        self._event_log: List[AgentEvent] = []

    # -- lifecycle -------------------------------------------------------------

    def start(self) -> None:
        super().start()
        self.status.is_running = True
        self._emit(EventType.AGENT_STARTED, {"message": "Application Agent online"})
        self.logger.info("Application Agent started (version=%s)", self.config.agent_version)

    def stop(self) -> None:
        self.status.is_running = False
        self._emit(EventType.AGENT_STOPPED, {"message": "Application Agent offline"})
        self.logger.info("Application Agent stopped")
        super().stop()

    def health_check(self) -> Dict[str, object]:
        self.status.apps_running = len(self.manager.list_running())
        self._emit(EventType.AGENT_HEALTH_CHECK, self.status.as_dict())
        return self.status.as_dict()

    # -- BaseAgent override ---------------------------------------------------

    def handle_message(self, message: AgentMessage) -> None:
        """Handle incoming Application Event messages from the bus."""
        event = message.event
        payload = message.payload
        reply_event = None
        reply_payload: Dict[str, Any] = {}

        try:
            if event == ApplicationEvents.START:
                name = str(payload.get("application_name", ""))
                resp = self.launch(name)
                reply_event = ApplicationEvents.STARTED
                # Extract details of the launched application
                running_list = self.manager.list_running()
                launched_app = next((app for app in running_list if app.display_name.lower() == name.lower()), None)
                reply_payload = {
                    "status": Status.SUCCESS,
                    "name": launched_app.display_name if launched_app else name,
                    "response": resp
                }

            elif event == ApplicationEvents.STOP:
                name = str(payload.get("application_name", ""))
                resp = self.close(name)
                reply_event = ApplicationEvents.STOPPED
                reply_payload = {"status": Status.SUCCESS, "name": name, "response": resp}

            elif event == ApplicationEvents.STATUS:
                name = str(payload.get("application_name", ""))
                installed = self.is_installed(name)
                reply_event = ApplicationEvents.STATUS_RESULT
                reply_payload = {"status": Status.SUCCESS, "name": name, "is_installed": installed}

            elif event == ApplicationEvents.LIST:
                running = self.list_running()
                reply_event = ApplicationEvents.LIST_RESULT
                reply_payload = {"status": Status.SUCCESS, "running": running}

        except Exception as exc:
            self.logger.error("Application Agent processing error: %s", exc)
            reply_event = ApplicationEvents.LIST_RESULT
            reply_payload = {"status": Status.FAILED, "error": str(exc)}

        if reply_event and self.bus:
            reply = message.create_reply(sender=self.name, event=reply_event, payload=reply_payload)
            self.bus.publish(reply)

    # -- core capability ---------------------------------------------------------

    def launch(self, name: str) -> str:
        """Launch an application by name. Returns '<Name> opens.' on success."""
        try:
            running = self.manager.launch(name)
        except ApplicationNotFoundError as exc:
            self.status.last_error = str(exc)
            self._emit(EventType.APPLICATION_LAUNCH_FAILED, {"name": name, "error": str(exc)})
            self.logger.error("Launch failed: %s", exc)
            raise
        self.status.apps_launched += 1
        self._emit(
            EventType.APPLICATION_LAUNCHED,
            {"name": running.display_name, "pid": running.pid, "executable": running.executable},
        )
        return f"{running.display_name} opens."

    def close(self, name: str) -> str:
        """Close a previously launched application."""
        try:
            self.manager.close(name)
        except ApplicationNotRunningError as exc:
            self.status.last_error = str(exc)
            self._emit(EventType.APPLICATION_NOT_RUNNING, {"name": name})
            raise
        self._emit(EventType.APPLICATION_CLOSED, {"name": name})
        return f"Closed '{name}'."

    def list_running(self) -> List[Dict[str, object]]:
        self._emit(EventType.APPLICATION_LIST_REQUESTED, {})
        return [app.to_dict() for app in self.manager.list_running()]

    def is_installed(self, name: str) -> bool:
        return self.manager.is_installed(name)

    # -- Agent Bus entry point (Day 2+) -----------------------------------------

    def handle_event(self, event: AgentEvent) -> Optional[AgentEvent]:
        """Placeholder dispatcher; wired up fully once Module 5 defines the
        Application Agent's bus-facing event contract."""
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
ApplicationAgentAPI = ApplicationAgent
