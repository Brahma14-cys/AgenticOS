"""
api.py
Public API surface of the Network Agent.

Wraps the NetworkManager and exposes methods intended to be called
directly or triggered by AgentMessage events.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional, Any

from source.agents.common.base_agent import BaseAgent
from source.agents.common.message import AgentMessage
from source.agents.common.events import NetworkEvents, Status

from .config import AgentConfig, DEFAULT_CONFIG, configure_logging
from .events import AgentEvent, EventType
from .tasks import NetworkAgentError, NetworkManager


@dataclass
class AgentStatus:
    """Runtime status / health snapshot of the Network Agent."""

    agent_name: str
    version: str
    is_running: bool = False
    queries_served: int = 0
    last_known_online: Optional[bool] = None
    last_error: Optional[str] = None

    def as_dict(self) -> Dict[str, object]:
        return {
            "agent_name": self.agent_name,
            "version": self.version,
            "is_running": self.is_running,
            "queries_served": self.queries_served,
            "last_known_online": self.last_known_online,
            "last_error": self.last_error,
        }


class NetworkAgent(BaseAgent):
    """Network Agent implementing BaseAgent."""

    def __init__(
        self,
        config: AgentConfig = DEFAULT_CONFIG,
        logger: Optional[logging.Logger] = None,
        bus: Any = None
    ) -> None:
        super().__init__(name="network_agent", bus=bus)
        self.config = config
        if logger:
            self.logger = logger
        self.manager = NetworkManager(config, self.logger)
        self.status = AgentStatus(agent_name=config.agent_name, version=config.agent_version)
        self._event_log: List[AgentEvent] = []

    # -- lifecycle -------------------------------------------------------------

    def start(self) -> None:
        super().start()
        self.status.is_running = True
        self._emit(EventType.AGENT_STARTED, {"message": "Network Agent online"})
        self.logger.info("Network Agent started (version=%s)", self.config.agent_version)

    def stop(self) -> None:
        self.status.is_running = False
        self._emit(EventType.AGENT_STOPPED, {"message": "Network Agent offline"})
        self.logger.info("Network Agent stopped")
        super().stop()

    def health_check(self) -> Dict[str, object]:
        self._emit(EventType.AGENT_HEALTH_CHECK, self.status.as_dict())
        return self.status.as_dict()

    # -- BaseAgent override ---------------------------------------------------

    def handle_message(self, message: AgentMessage) -> None:
        """Handle incoming Network Event messages from the bus."""
        event = message.event
        payload = message.payload
        reply_event = None
        reply_payload: Dict[str, Any] = {}

        try:
            if event == NetworkEvents.STATUS:
                # Get raw status details
                status_obj = self.manager.get_status()
                self.status.queries_served += 1
                self._note_connectivity_change(status_obj.is_online)
                self._emit(EventType.NETWORK_STATUS_REPORTED, status_obj.to_dict())

                up_interfaces = [iface.name for iface in status_obj.interfaces if iface.is_up]
                data = status_obj.to_dict()

                reply_event = NetworkEvents.STATUS_RESULT
                reply_payload = {
                    "status": Status.SUCCESS,
                    "is_online": status_obj.is_online,
                    "up_interfaces": up_interfaces,
                    "mb_sent": data["mb_sent"],
                    "mb_recv": data["mb_recv"]
                }

            elif event == NetworkEvents.PING:
                online = self.is_online()
                reply_event = NetworkEvents.PING_RESULT
                reply_payload = {"status": Status.SUCCESS, "is_online": online}

            elif event == NetworkEvents.INTERNET_CHECK:
                online = self.is_online()
                reply_event = NetworkEvents.INTERNET_OK if online else NetworkEvents.INTERNET_FAILED
                reply_payload = {"status": Status.SUCCESS, "is_online": online}

            elif event == NetworkEvents.SCAN:
                status_snap = self.get_status_snapshot()
                reply_event = NetworkEvents.SCAN_RESULT
                reply_payload = {"status": Status.SUCCESS, "snapshot": status_snap}

        except Exception as exc:
            self.logger.error("Network Agent processing error: %s", exc)
            reply_event = NetworkEvents.STATUS_RESULT
            reply_payload = {"status": Status.FAILED, "error": str(exc)}

        if reply_event and self.bus:
            reply = message.create_reply(sender=self.name, event=reply_event, payload=reply_payload)
            self.bus.publish(reply)

    # -- core capability ---------------------------------------------------------

    def get_network_status(self) -> str:
        """Human-readable network status: online/offline, interfaces, throughput."""
        try:
            status = self.manager.get_status()
        except NetworkAgentError as exc:
            self.status.last_error = str(exc)
            self._emit(EventType.NETWORK_QUERY_FAILED, {"error": str(exc)})
            self.logger.error("Network query failed: %s", exc)
            raise
        finally:
            self.status.queries_served += 1

        self._note_connectivity_change(status.is_online)
        self._emit(EventType.NETWORK_STATUS_REPORTED, status.to_dict())

        up_interfaces = [iface.name for iface in status.interfaces if iface.is_up]
        data = status.to_dict()
        return (
            f"Network status: {'Online' if status.is_online else 'Offline'}\n"
            f"Active interfaces: {', '.join(up_interfaces) if up_interfaces else '(none)'}\n"
            f"Data sent: {data['mb_sent']} MB, received: {data['mb_recv']} MB"
        )

    def is_online(self) -> bool:
        online = self.manager.check_connectivity()
        self._note_connectivity_change(online)
        return online

    def get_status_snapshot(self) -> Dict[str, object]:
        """Raw structured snapshot, for callers that want data instead of prose."""
        return self.manager.get_status().to_dict()

    # -- Agent Bus entry point (Day 2+) -----------------------------------------

    def handle_event(self, event: AgentEvent) -> Optional[AgentEvent]:
        """Placeholder dispatcher; wired up fully once Module 5 defines the
        Network Agent's bus-facing event contract."""
        self.logger.debug("Received bus event: %s", event.event_type)
        return None

    # -- internal ------------------------------------------------------------------

    def _note_connectivity_change(self, online: bool) -> None:
        previous = self.status.last_known_online
        if previous is not None and previous != online:
            event_type = EventType.CONNECTIVITY_RESTORED if online else EventType.CONNECTIVITY_LOST
            self._emit(event_type, {"is_online": online})
            self.logger.warning("Connectivity changed: %s -> %s", previous, online)
        self.status.last_known_online = online

    def _emit(self, event_type: EventType, payload: Dict[str, object]) -> AgentEvent:
        event = AgentEvent(event_type=event_type, source_agent=self.config.agent_id, payload=payload)
        self._event_log.append(event)
        return event

    def get_event_log(self) -> List[AgentEvent]:
        return list(self._event_log)


# Maintain backward compatibility
NetworkAgentAPI = NetworkAgent
