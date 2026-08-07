"""
api.py
Public API surface of the Intent Agent.

Wraps the CommandParser and exposes methods intended to be called
directly (from main.py). Resolved intents are dispatched via event publishing
over the Agent Bus, making this agent fully decoupled from others.
"""

from __future__ import annotations

import logging
import queue
import threading
from dataclasses import dataclass
from typing import Dict, List, Optional, Any

from source.agents.common.base_agent import BaseAgent
from source.agents.common.message import AgentMessage
from source.agents.common.events import (
    IntentEvents,
    MemoryEvents,
    FileEvents,
    ApplicationEvents,
    NetworkEvents,
    DeviceEvents,
    SecurityEvents,
    Status
)

from .config import AgentConfig, DEFAULT_CONFIG, configure_logging
from .events import AgentEvent, EventType, IntentType
from .tasks import CommandParser, IntentResult


@dataclass
class AgentStatus:
    """Runtime status / health snapshot of the Intent Agent."""

    agent_name: str
    version: str
    is_running: bool = False
    commands_processed: int = 0
    unknown_commands: int = 0
    last_intent: Optional[str] = None

    def as_dict(self) -> Dict[str, object]:
        """Serialize status for the Module 3 health-check contract."""
        return {
            "agent_name": self.agent_name,
            "version": self.version,
            "is_running": self.is_running,
            "commands_processed": self.commands_processed,
            "unknown_commands": self.unknown_commands,
            "last_intent": self.last_intent,
        }


class LocalAgentBus:
    """A thread-safe in-memory Agent Bus for routing messages during local execution/testing."""

    def __init__(self) -> None:
        self._agents: Dict[str, BaseAgent] = {}
        self._lock = threading.Lock()

    def register(self, agent: BaseAgent) -> None:
        with self._lock:
            self._agents[agent.name] = agent

    def unregister(self, name: str) -> None:
        with self._lock:
            self._agents.pop(name, None)

    def publish(self, message: AgentMessage) -> None:
        dest = message.destination
        with self._lock:
            agent = self._agents.get(dest)
        if agent:
            agent.receive(message)

    def heartbeat(self, agent_name: str) -> None:
        pass


class IntentAgent(BaseAgent):
    """
    Intent Agent implementing BaseAgent.
    
    Routes resolved intents to respective agents via AgentMessage publish/receive.
    """

    def __init__(
        self,
        config: AgentConfig = DEFAULT_CONFIG,
        logger: Optional[logging.Logger] = None,
        bus: Any = None,
    ) -> None:
        super().__init__(name="intent_agent", bus=bus)
        
        self.config = config
        if logger:
            self.logger = logger
        
        self.parser = CommandParser(config)
        self.status = AgentStatus(agent_name=config.agent_name, version=config.agent_version)
        self._event_log: List[AgentEvent] = []
        self._active_file: Optional[str] = None

        # Asynchronously wait mapping
        self._pending_requests: Dict[str, queue.Queue[AgentMessage]] = {}
        self._lock = threading.Lock()

    # -- lifecycle ---------------------------------------------------------

    def start(self) -> None:
        """Mark the agent as running, register it, and start threads."""
        super().start()
        self.status.is_running = True
        self._emit(EventType.AGENT_STARTED, {"message": "Intent Agent online"})
        self.logger.info("Intent Agent started (version=%s)", self.config.agent_version)

    def stop(self) -> None:
        """Mark the agent as stopped, unregister it, and stop threads."""
        self.status.is_running = False
        self._emit(EventType.AGENT_STOPPED, {"message": "Intent Agent offline"})
        self.logger.info("Intent Agent stopped")
        super().stop()

    def health_check(self) -> Dict[str, object]:
        """Return a health snapshot, matching the health check contract."""
        self._emit(EventType.AGENT_HEALTH_CHECK, self.status.as_dict())
        return self.status.as_dict()

    # -- BaseAgent required override ---------------------------------------

    def handle_message(self, message: AgentMessage) -> None:
        """Process incoming AgentMessages from the Agent Bus."""
        # Check if this is a reply to an outstanding request
        if message.correlation_id:
            with self._lock:
                reply_queue = self._pending_requests.get(message.correlation_id)
            if reply_queue:
                reply_queue.put(message)
                return

        # Direct bus requests (e.g. Intent classify request from outside)
        if message.event == IntentEvents.CLASSIFY:
            raw_text = str(message.payload.get("raw_text", ""))
            result = self.parser.parse(raw_text)
            
            response_event = IntentEvents.RESPONSE if result.is_known else IntentEvents.FAILED
            reply = message.create_reply(
                sender=self.name,
                event=response_event,
                payload={
                    "intent": result.intent.value,
                    "confidence": result.confidence,
                    "entities": result.entities,
                }
            )
            if self.bus:
                self.bus.publish(reply)

    # -- Helper for synchronous request-response over Agent Bus -----------

    def _send_and_wait(
        self,
        destination: str,
        event: str,
        payload: Dict[str, Any],
        timeout: float = 5.0,
        retries: int = 2
    ) -> AgentMessage:
        """Send an AgentMessage to the bus and wait synchronously for the response."""
        for attempt in range(retries + 1):
            reply_queue = queue.Queue()
            
            # Construct message first to obtain the auto-generated unique message_id
            msg = AgentMessage(
                source=self.name,
                destination=destination,
                event=event,
                payload=payload,
                reply_to=self.name
            )
            correlation_id = msg.message_id

            with self._lock:
                self._pending_requests[correlation_id] = reply_queue

            if self.bus:
                self.bus.publish(msg)
            else:
                self.logger.warning("No bus connected; request failed")
                raise RuntimeError("No Agent Bus configured")

            try:
                response = reply_queue.get(timeout=timeout)
                return response
            except queue.Empty:
                self.logger.warning(
                    f"Timeout waiting for reply to {event} from {destination} (attempt {attempt + 1}/{retries + 1})"
                )
                if attempt == retries:
                    raise TimeoutError(f"Timeout waiting for reply from {destination}")
            finally:
                with self._lock:
                    self._pending_requests.pop(correlation_id, None)

    # -- core capability -----------------------------------------------------

    def process_command(self, raw_text: str) -> IntentResult:
        """Classify a raw command and update metrics."""
        self._emit(EventType.INTENT_RECEIVED, {"raw_text": raw_text})
        result = self.parser.parse(raw_text)

        self.status.commands_processed += 1
        self.status.last_intent = result.intent.value

        if result.is_known:
            self.logger.info(
                "Resolved '%s' -> %s (confidence=%.2f, entities=%s)",
                raw_text, result.intent.value, result.confidence, result.entities,
            )
            self._emit(
                EventType.INTENT_RESOLVED,
                {
                    "raw_text": raw_text,
                    "intent": result.intent.value,
                    "confidence": result.confidence,
                    "entities": result.entities,
                },
            )
        else:
            self.status.unknown_commands += 1
            self.logger.warning(
                "Could not resolve command: '%s' (confidence=%.2f)",
                raw_text, result.confidence,
            )
            self._emit(
                EventType.INTENT_FAILED,
                {"raw_text": raw_text, "confidence": result.confidence},
            )

        return result

    def handle_command(self, raw_text: str) -> str:
        """Full Day 3 pipeline: classify, authorize, route to agent via Bus, and log history."""
        result = self.process_command(raw_text)

        # Event-driven Security Agent authorization
        try:
            auth_reply = self._send_and_wait(
                destination="security_agent",
                event=SecurityEvents.SCAN,
                payload={"raw_text": raw_text, "intent": result.intent.value}
            )
            allowed = auth_reply.payload.get("allowed", False)
            reason = auth_reply.payload.get("reason", "Unknown security decision")
        except Exception as exc:
            self.logger.error("Security authorization service call failed: %s", exc)
            allowed = False
            reason = f"Security check failed: {exc}"

        if not allowed:
            response = f"Blocked by security policy: {reason}"
            self.logger.warning("Command blocked: '%s' (%s)", raw_text, reason)
        else:
            response = self._execute_event_driven(result)

        # Log to Memory Agent asynchronously
        try:
            self.bus.publish(AgentMessage(
                source=self.name,
                destination="memory_agent",
                event=MemoryEvents.SAVE,
                payload={"command": raw_text, "intent": result.intent.value, "response": response, "log_only": True}
            ))
        except Exception as exc:
            self.logger.error("Failed to log command to Memory Agent: %s", exc)

        return response

    def _execute_event_driven(self, result: IntentResult) -> str:
        """Route classified intent to destination agent purely via the Agent Bus."""
        intent = result.intent
        entities = result.entities

        # -- Memory Agent -----------------------------------------------------
        if intent is IntentType.REMEMBER_FACT:
            try:
                reply = self._send_and_wait(
                    destination="memory_agent",
                    event=MemoryEvents.SAVE,
                    payload={"key": entities.get("key", "note"), "value": entities.get("value", ""), "command": result.raw_text}
                )
                return reply.payload.get("response", "Stored successfully.")
            except Exception as exc:
                return f"Memory Agent communication failed: {exc}"

        if intent is IntentType.RECALL_FACT:
            key = entities.get("key", "")
            if not key:
                return "I couldn't tell what you're asking me to recall."
            try:
                reply = self._send_and_wait(
                    destination="memory_agent",
                    event=MemoryEvents.READ,
                    payload={"key": key}
                )
                if reply.payload.get("status") == Status.FAILED:
                    return f"I don't have anything stored for '{key}'."
                return reply.payload.get("value", "")
            except Exception as exc:
                return f"Memory Agent communication failed: {exc}"

        # -- File Agent ---------------------------------------------------------
        if intent is IntentType.CREATE_FILE:
            path = entities.get("path", "")
            self._active_file = path
            try:
                reply = self._send_and_wait(
                    destination="file_agent",
                    event=FileEvents.CREATE,
                    payload={"path": path}
                )
                if reply.payload.get("status") == Status.FAILED:
                    err_msg = reply.payload.get("error", "")
                    if "already exists" in err_msg.lower():
                        return f"'{path}' already exists. Using it as the active file."
                    return err_msg
                return f"Created '{path}'."
            except Exception as exc:
                return f"File Agent communication failed: {exc}"

        if intent is IntentType.WRITE_FILE:
            path = entities.get("path") or self._active_file
            if not path:
                return "No active file to write to. Try 'create file <name>' first."
            try:
                reply = self._send_and_wait(
                    destination="file_agent",
                    event=FileEvents.WRITE,
                    payload={"path": path, "content": entities.get("content", "")}
                )
                self._active_file = path
                if reply.payload.get("status") == Status.FAILED:
                    return reply.payload.get("error", "Write failed")
                return f"Written to '{path}' successfully."
            except Exception as exc:
                return f"File Agent communication failed: {exc}"

        if intent is IntentType.READ_FILE:
            try:
                reply = self._send_and_wait(
                    destination="file_agent",
                    event=FileEvents.READ,
                    payload={"path": entities.get("path", "")}
                )
                if reply.payload.get("status") == Status.FAILED:
                    return reply.payload.get("error", "Read failed")
                return reply.payload.get("content", "")
            except Exception as exc:
                return f"File Agent communication failed: {exc}"

        if intent is IntentType.DELETE_FILE:
            try:
                reply = self._send_and_wait(
                    destination="file_agent",
                    event=FileEvents.DELETE,
                    payload={"path": entities.get("path", "")}
                )
                if reply.payload.get("status") == Status.FAILED:
                    return reply.payload.get("error", "Delete failed")
                return f"Deleted '{entities.get('path', '')}'."
            except Exception as exc:
                return f"File Agent communication failed: {exc}"

        if intent is IntentType.RENAME_FILE:
            try:
                reply = self._send_and_wait(
                    destination="file_agent",
                    event=FileEvents.RENAME,
                    payload={"path": entities.get("path", ""), "new_name": entities.get("new_name", "")}
                )
                if reply.payload.get("status") == Status.FAILED:
                    return reply.payload.get("error", "Rename failed")
                return f"Renamed to '{entities.get('new_name', '')}'."
            except Exception as exc:
                return f"File Agent communication failed: {exc}"

        if intent is IntentType.MOVE_FILE:
            try:
                reply = self._send_and_wait(
                    destination="file_agent",
                    event=FileEvents.MOVE,
                    payload={"source": entities.get("source", ""), "destination": entities.get("destination", "")}
                )
                if reply.payload.get("status") == Status.FAILED:
                    return reply.payload.get("error", "Move failed")
                return f"Moved to '{entities.get('destination', '')}'."
            except Exception as exc:
                return f"File Agent communication failed: {exc}"

        if intent is IntentType.COPY_FILE:
            try:
                reply = self._send_and_wait(
                    destination="file_agent",
                    event=FileEvents.COPY,
                    payload={"source": entities.get("source", ""), "destination": entities.get("destination", "")}
                )
                if reply.payload.get("status") == Status.FAILED:
                    return reply.payload.get("error", "Copy failed")
                return f"Copied to '{entities.get('destination', '')}'."
            except Exception as exc:
                return f"File Agent communication failed: {exc}"

        if intent is IntentType.LIST_FILES:
            try:
                reply = self._send_and_wait(
                    destination="file_agent",
                    event=FileEvents.LIST,
                    payload={"path": "."}
                )
                if reply.payload.get("status") == Status.FAILED:
                    return reply.payload.get("error", "List failed")
                names = [entry["name"] for entry in reply.payload.get("entries", [])]
                return ", ".join(names) if names else "(workspace is empty)"
            except Exception as exc:
                return f"File Agent communication failed: {exc}"

        if intent is IntentType.SEARCH_FILE:
            try:
                reply = self._send_and_wait(
                    destination="file_agent",
                    event=FileEvents.SEARCH,
                    payload={"pattern": entities.get("pattern", "")}
                )
                if reply.payload.get("status") == Status.FAILED:
                    return reply.payload.get("error", "Search failed")
                names = [entry["name"] for entry in reply.payload.get("entries", [])]
                return f"File Found: {', '.join(names)}" if names else "File Not Found."
            except Exception as exc:
                return f"File Agent communication failed: {exc}"

        if intent is IntentType.FILE_INFO:
            try:
                reply = self._send_and_wait(
                    destination="file_agent",
                    event=FileEvents.READ,  # Use FileEvents.READ with info action
                    payload={"action": "info", "path": entities.get("path", "")}
                )
                if reply.payload.get("status") == Status.FAILED:
                    return reply.payload.get("error", "Info failed")
                return str(reply.payload.get("info", {}))
            except Exception as exc:
                return f"File Agent communication failed: {exc}"

        # -- Application Agent --------------------------------------------------
        if intent is IntentType.OPEN_APPLICATION:
            try:
                reply = self._send_and_wait(
                    destination="application_agent",
                    event=ApplicationEvents.START,
                    payload={"application_name": entities.get("application_name", "")}
                )
                if reply.payload.get("status") == Status.FAILED:
                    return reply.payload.get("error", "Launch failed")
                return f"{reply.payload.get('name', '')} opens."
            except Exception as exc:
                return f"Application Agent communication failed: {exc}"

        if intent is IntentType.CLOSE_APPLICATION:
            try:
                reply = self._send_and_wait(
                    destination="application_agent",
                    event=ApplicationEvents.STOP,
                    payload={"application_name": entities.get("application_name", "")}
                )
                if reply.payload.get("status") == Status.FAILED:
                    return reply.payload.get("error", "Close failed")
                return f"Closed '{entities.get('application_name', '')}'."
            except Exception as exc:
                return f"Application Agent communication failed: {exc}"

        # -- Device Agent ---------------------------------------------------------
        if intent is IntentType.DETECT_HARDWARE:
            try:
                reply = self._send_and_wait(
                    destination="device_agent",
                    event=DeviceEvents.SCAN,
                    payload={}
                )
                if reply.payload.get("status") == Status.FAILED:
                    return reply.payload.get("error", "Hardware detection failed")
                data = reply.payload.get("result", {})
                cpu = data.get("cpu", {})
                mem = data.get("memory", {})
                disk = data.get("disk", {})
                gpu = data.get("gpu", {})
                gpu_line = ", ".join(gpu.get("devices", [])) if gpu.get("available") else "No dedicated GPU detected"
                return (
                    f"CPU: {cpu.get('logical_cores')} cores, {cpu.get('usage_percent')}% usage\n"
                    f"RAM: {mem.get('total_gb')} GB total, {mem.get('used_percent')}% used\n"
                    f"Disk: {disk.get('total_gb')} GB total, {disk.get('used_percent')}% used\n"
                    f"GPU: {gpu_line}"
                )
            except Exception as exc:
                return f"Device Agent communication failed: {exc}"

        if intent is IntentType.GET_CPU_USAGE:
            try:
                reply = self._send_and_wait(
                    destination="device_agent",
                    event=DeviceEvents.CPU_INFO,
                    payload={}
                )
                if reply.payload.get("status") == Status.FAILED:
                    return reply.payload.get("error", "CPU query failed")
                return f"CPU Usage: {reply.payload.get('usage_percent')}%"
            except Exception as exc:
                return f"Device Agent communication failed: {exc}"

        if intent is IntentType.GET_MEMORY_USAGE:
            try:
                reply = self._send_and_wait(
                    destination="device_agent",
                    event=DeviceEvents.RAM_INFO,
                    payload={}
                )
                if reply.payload.get("status") == Status.FAILED:
                    return reply.payload.get("error", "RAM query failed")
                return f"Memory Usage: {reply.payload.get('used_percent')}% ({reply.payload.get('available_gb')} GB free)"
            except Exception as exc:
                return f"Device Agent communication failed: {exc}"

        if intent is IntentType.GET_DISK_USAGE:
            try:
                reply = self._send_and_wait(
                    destination="device_agent",
                    event=DeviceEvents.STORAGE_INFO,
                    payload={}
                )
                if reply.payload.get("status") == Status.FAILED:
                    return reply.payload.get("error", "Disk query failed")
                return f"Disk Usage: {reply.payload.get('used_percent')}% used ({reply.payload.get('free_gb')} GB free of {reply.payload.get('total_gb')} GB)"
            except Exception as exc:
                return f"Device Agent communication failed: {exc}"

        # -- Network Agent --------------------------------------------------------
        if intent is IntentType.GET_NETWORK_STATUS:
            try:
                reply = self._send_and_wait(
                    destination="network_agent",
                    event=NetworkEvents.STATUS,
                    payload={}
                )
                if reply.payload.get("status") == Status.FAILED:
                    return reply.payload.get("error", "Network status query failed")
                up_interfaces = reply.payload.get("up_interfaces", [])
                return (
                    f"Network status: {'Online' if reply.payload.get('is_online') else 'Offline'}\n"
                    f"Active interfaces: {', '.join(up_interfaces) if up_interfaces else '(none)'}\n"
                    f"Data sent: {reply.payload.get('mb_sent')} MB, received: {reply.payload.get('mb_recv')} MB"
                )
            except Exception as exc:
                return f"Network Agent communication failed: {exc}"

        # -- System control (authorized by the Security Agent) ---------------------
        if intent is IntentType.SYSTEM_SHUTDOWN:
            self.logger.warning("System shutdown requested via command: '%s'", result.raw_text)
            return "System shutdown initiated. (simulated - no real shutdown is performed by AgenticOS in this environment)"

        if intent is IntentType.SYSTEM_RESTART:
            self.logger.warning("System restart requested via command: '%s'", result.raw_text)
            return "System restart initiated. (simulated - no real restart is performed by AgenticOS in this environment)"

        if intent is IntentType.UNKNOWN:
            return "Sorry, I didn't understand that command."

        return f"Acknowledged: {intent.value} (handler not yet connected)"

    def handle_event(self, event: AgentEvent) -> Optional[AgentEvent]:
        """
        Entry point for messages arriving over the Agent Bus (Day 2+).
        """
        if event.event_type is not EventType.INTENT_RECEIVED:
            self.logger.debug("Ignoring unsupported event type: %s", event.event_type)
            return None

        raw_text = str(event.payload.get("raw_text", ""))
        result = self.process_command(raw_text)

        response_type = EventType.INTENT_RESOLVED if result.is_known else EventType.INTENT_FAILED
        return AgentEvent(
            event_type=response_type,
            source_agent=self.config.agent_id,
            target_agent=event.source_agent,
            payload={
                "intent": result.intent.value,
                "confidence": result.confidence,
                "entities": result.entities,
            },
        )

    # -- internal ------------------------------------------------------------

    def _emit(self, event_type: EventType, payload: Dict[str, object]) -> AgentEvent:
        """Record an event locally."""
        event = AgentEvent(event_type=event_type, source_agent=self.config.agent_id, payload=payload)
        self._event_log.append(event)
        return event

    def get_event_log(self) -> List[AgentEvent]:
        """Return the in-memory event log."""
        return list(self._event_log)


# Maintain backward compatibility
IntentAgentAPI = IntentAgent
