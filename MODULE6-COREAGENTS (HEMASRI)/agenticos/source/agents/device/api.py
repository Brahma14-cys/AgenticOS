"""
api.py
Public API surface of the Device Agent.

Wraps the DeviceManager and exposes methods intended to be called directly
or triggered by AgentMessage events.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional, Any

from source.agents.common.base_agent import BaseAgent
from source.agents.common.message import AgentMessage
from source.agents.common.events import DeviceEvents, Status

from .config import AgentConfig, DEFAULT_CONFIG, configure_logging
from .events import AgentEvent, EventType
from .tasks import DeviceAgentError, DeviceManager


@dataclass
class AgentStatus:
    """Runtime status / health snapshot of the Device Agent."""

    agent_name: str
    version: str
    is_running: bool = False
    queries_served: int = 0
    last_error: Optional[str] = None

    def as_dict(self) -> Dict[str, object]:
        return {
            "agent_name": self.agent_name,
            "version": self.version,
            "is_running": self.is_running,
            "queries_served": self.queries_served,
            "last_error": self.last_error,
        }


class DeviceAgent(BaseAgent):
    """Device Agent implementing BaseAgent."""

    def __init__(
        self,
        config: AgentConfig = DEFAULT_CONFIG,
        logger: Optional[logging.Logger] = None,
        bus: Any = None
    ) -> None:
        super().__init__(name="device_agent", bus=bus)
        self.config = config
        if logger:
            self.logger = logger
        self.manager = DeviceManager(config, self.logger)
        self.status = AgentStatus(agent_name=config.agent_name, version=config.agent_version)
        self._event_log: List[AgentEvent] = []

    # -- lifecycle -------------------------------------------------------------

    def start(self) -> None:
        super().start()
        self.status.is_running = True
        self._emit(EventType.AGENT_STARTED, {"message": "Device Agent online"})
        self.logger.info("Device Agent started (version=%s)", self.config.agent_version)

    def stop(self) -> None:
        self.status.is_running = False
        self._emit(EventType.AGENT_STOPPED, {"message": "Device Agent offline"})
        self.logger.info("Device Agent stopped")
        super().stop()

    def health_check(self) -> Dict[str, object]:
        self._emit(EventType.AGENT_HEALTH_CHECK, self.status.as_dict())
        return self.status.as_dict()

    # -- BaseAgent override ---------------------------------------------------

    def handle_message(self, message: AgentMessage) -> None:
        """Handle incoming Device Event messages from the bus."""
        event = message.event
        reply_event = DeviceEvents.RESULT
        reply_payload: Dict[str, Any] = {}

        try:
            if event == DeviceEvents.SCAN:
                snapshot = self.get_hardware_snapshot()
                reply_payload = {"status": Status.SUCCESS, "result": snapshot}

            elif event == DeviceEvents.CPU_INFO:
                info = self._run(self.manager.get_cpu_info)
                self._emit(EventType.CPU_USAGE_REPORTED, info.to_dict())
                reply_payload = {"status": Status.SUCCESS, "usage_percent": info.usage_percent}

            elif event == DeviceEvents.RAM_INFO:
                info = self._run(self.manager.get_memory_info)
                self._emit(EventType.MEMORY_USAGE_REPORTED, info.to_dict())
                data = info.to_dict()
                reply_payload = {
                    "status": Status.SUCCESS,
                    "used_percent": info.used_percent,
                    "available_gb": data["available_gb"]
                }

            elif event == DeviceEvents.STORAGE_INFO:
                info = self._run(self.manager.get_disk_info)
                self._emit(EventType.DISK_USAGE_REPORTED, info.to_dict())
                data = info.to_dict()
                reply_payload = {
                    "status": Status.SUCCESS,
                    "used_percent": data["used_percent"],
                    "free_gb": data["free_gb"],
                    "total_gb": data["total_gb"]
                }

            elif event == DeviceEvents.GPU_INFO:
                snapshot = self._run(self.manager.detect_hardware)
                reply_payload = {"status": Status.SUCCESS, "gpu": snapshot.gpu.to_dict()}

            elif event == DeviceEvents.USB_INFO:
                # Mock or retrieve USB info from detect_hardware if available
                reply_payload = {"status": Status.SUCCESS, "usb": []}

            elif event == DeviceEvents.BATTERY_INFO:
                reply_payload = {"status": Status.SUCCESS, "battery": {}}

        except Exception as exc:
            self.logger.error("Device Agent processing error: %s", exc)
            reply_payload = {"status": Status.FAILED, "error": str(exc)}

        if reply_event and self.bus:
            reply = message.create_reply(sender=self.name, event=reply_event, payload=reply_payload)
            self.bus.publish(reply)

    # -- core capability ---------------------------------------------------------

    def detect_hardware(self) -> str:
        """
        Satisfies AGENT-104: "Detect hardware" -> a human-readable report
        naming CPU, RAM, and GPU.
        """
        snapshot = self._run(self.manager.detect_hardware)
        self._emit(EventType.HARDWARE_DETECTED, snapshot.to_dict())
        cpu, mem, disk, gpu = snapshot.cpu, snapshot.memory, snapshot.disk, snapshot.gpu
        gpu_line = ", ".join(gpu.devices) if gpu.available else "No dedicated GPU detected"
        return (
            f"CPU: {cpu.logical_cores} cores, {cpu.usage_percent}% usage\n"
            f"RAM: {mem.to_dict()['total_gb']} GB total, {mem.used_percent}% used\n"
            f"Disk: {disk.to_dict()['total_gb']} GB total, {disk.used_percent}% used\n"
            f"GPU: {gpu_line}"
        )

    def get_cpu_usage(self) -> str:
        info = self._run(self.manager.get_cpu_info)
        self._emit(EventType.CPU_USAGE_REPORTED, info.to_dict())
        return f"CPU Usage: {info.usage_percent}%"

    def get_memory_usage(self) -> str:
        info = self._run(self.manager.get_memory_info)
        self._emit(EventType.MEMORY_USAGE_REPORTED, info.to_dict())
        return f"Memory Usage: {info.used_percent}% ({info.to_dict()['available_gb']} GB free)"

    def get_disk_usage(self) -> str:
        info = self._run(self.manager.get_disk_info)
        self._emit(EventType.DISK_USAGE_REPORTED, info.to_dict())
        data = info.to_dict()
        return f"Disk Usage: {data['used_percent']}% used ({data['free_gb']} GB free of {data['total_gb']} GB)"

    def get_hardware_snapshot(self) -> Dict[str, object]:
        """Raw structured snapshot, for callers that want data instead of prose."""
        return self._run(self.manager.detect_hardware).to_dict()

    # -- Agent Bus entry point (Day 2+) -----------------------------------------

    def handle_event(self, event: AgentEvent) -> Optional[AgentEvent]:
        """Placeholder dispatcher; wired up fully once Module 5 defines the
        Device Agent's bus-facing event contract."""
        self.logger.debug("Received bus event: %s", event.event_type)
        return None

    # -- internal ------------------------------------------------------------------

    def _run(self, func, *args):
        try:
            return func(*args)
        except DeviceAgentError as exc:
            self.status.last_error = str(exc)
            self._emit(EventType.DEVICE_QUERY_FAILED, {"error": str(exc)})
            self.logger.error("Device query failed: %s", exc)
            raise
        finally:
            self.status.queries_served += 1

    def _emit(self, event_type: EventType, payload: Dict[str, object]) -> AgentEvent:
        event = AgentEvent(event_type=event_type, source_agent=self.config.agent_id, payload=payload)
        self._event_log.append(event)
        return event

    def get_event_log(self) -> List[AgentEvent]:
        return list(self._event_log)


# Maintain backward compatibility
DeviceAgentAPI = DeviceAgent
