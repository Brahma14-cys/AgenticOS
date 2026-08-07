"""
api.py
Public API surface of the File Agent.

Wraps the FileManager and exposes methods intended to be called directly
or triggered by AgentMessage events.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional, Any

from source.agents.common.base_agent import BaseAgent
from source.agents.common.message import AgentMessage
from source.agents.common.events import FileEvents, Status

from .config import AgentConfig, DEFAULT_CONFIG, configure_logging
from .events import AgentEvent, EventType
from .tasks import FileAgentError, FileManager


@dataclass
class AgentStatus:
    """Runtime status / health snapshot of the File Agent."""

    agent_name: str
    version: str
    is_running: bool = False
    operations_performed: int = 0
    last_error: Optional[str] = None

    def as_dict(self) -> Dict[str, object]:
        return {
            "agent_name": self.agent_name,
            "version": self.version,
            "is_running": self.is_running,
            "operations_performed": self.operations_performed,
            "last_error": self.last_error,
        }


class FileAgent(BaseAgent):
    """File Agent implementing BaseAgent."""

    def __init__(
        self,
        config: AgentConfig = DEFAULT_CONFIG,
        logger: Optional[logging.Logger] = None,
        bus: Any = None
    ) -> None:
        super().__init__(name="file_agent", bus=bus)
        self.config = config
        if logger:
            self.logger = logger
        self.manager = FileManager(config, self.logger)
        self.status = AgentStatus(agent_name=config.agent_name, version=config.agent_version)
        self._event_log: List[AgentEvent] = []

    # -- lifecycle -------------------------------------------------------------

    def start(self) -> None:
        super().start()
        self.status.is_running = True
        self._emit(EventType.AGENT_STARTED, {"message": "File Agent online"})
        self.logger.info("File Agent started (version=%s)", self.config.agent_version)

    def stop(self) -> None:
        self.status.is_running = False
        self._emit(EventType.AGENT_STOPPED, {"message": "File Agent offline"})
        self.logger.info("File Agent stopped")
        super().stop()

    def health_check(self) -> Dict[str, object]:
        self._emit(EventType.AGENT_HEALTH_CHECK, self.status.as_dict())
        return self.status.as_dict()

    # -- BaseAgent override ---------------------------------------------------

    def handle_message(self, message: AgentMessage) -> None:
        """Handle incoming File Event messages from the bus."""
        event = message.event
        payload = message.payload
        reply_event = None
        reply_payload: Dict[str, Any] = {}

        try:
            if event == FileEvents.CREATE:
                path = str(payload.get("path", ""))
                overwrite = bool(payload.get("overwrite", False))
                resp = self.create_file(path, overwrite)
                reply_event = FileEvents.CREATED
                reply_payload = {"status": Status.SUCCESS, "path": path, "response": resp}

            elif event == FileEvents.WRITE:
                path = str(payload.get("path", ""))
                content = str(payload.get("content", ""))
                append = bool(payload.get("append", False))
                resp = self.write_file(path, content, append)
                reply_event = FileEvents.WRITTEN
                reply_payload = {"status": Status.SUCCESS, "path": path, "response": resp}

            elif event == FileEvents.READ:
                path = str(payload.get("path", ""))
                action = str(payload.get("action", ""))
                if action == "info":
                    info = self.file_info(path)
                    reply_event = FileEvents.CONTENT
                    reply_payload = {"status": Status.SUCCESS, "path": path, "info": info}
                else:
                    content = self.read_file(path)
                    reply_event = FileEvents.CONTENT
                    reply_payload = {"status": Status.SUCCESS, "path": path, "content": content}

            elif event == FileEvents.DELETE:
                path = str(payload.get("path", ""))
                resp = self.delete_file(path)
                reply_event = FileEvents.DELETED
                reply_payload = {"status": Status.SUCCESS, "path": path, "response": resp}

            elif event == FileEvents.MOVE:
                source = str(payload.get("source", ""))
                destination = str(payload.get("destination", ""))
                resp = self.move(source, destination)
                reply_event = FileEvents.MOVED
                reply_payload = {"status": Status.SUCCESS, "source": source, "destination": destination, "response": resp}

            elif event == FileEvents.COPY:
                source = str(payload.get("source", ""))
                destination = str(payload.get("destination", ""))
                resp = self.copy(source, destination)
                reply_event = FileEvents.COPIED
                reply_payload = {"status": Status.SUCCESS, "source": source, "destination": destination, "response": resp}

            elif event == FileEvents.RENAME:
                path = str(payload.get("path", ""))
                new_name = str(payload.get("new_name", ""))
                resp = self.rename(path, new_name)
                reply_event = FileEvents.RENAMED
                reply_payload = {"status": Status.SUCCESS, "path": path, "new_name": new_name, "response": resp}

            elif event == FileEvents.LIST:
                path = str(payload.get("path", "."))
                entries = self.list_directory(path)
                reply_event = FileEvents.LIST_RESULT
                reply_payload = {"status": Status.SUCCESS, "path": path, "entries": entries}

            elif event == FileEvents.SEARCH:
                pattern = str(payload.get("pattern", ""))
                path = str(payload.get("path", "."))
                entries = self.search(pattern, path)
                reply_event = FileEvents.FOUND
                reply_payload = {"status": Status.SUCCESS, "pattern": pattern, "path": path, "entries": entries}

        except Exception as exc:
            self.logger.error("File Agent processing error: %s", exc)
            reply_event = FileEvents.CONTENT
            reply_payload = {"status": Status.FAILED, "error": str(exc)}

        if reply_event and self.bus:
            reply = message.create_reply(sender=self.name, event=reply_event, payload=reply_payload)
            self.bus.publish(reply)

    # -- core capability ---------------------------------------------------------

    def create_file(self, path: str, overwrite: bool = False) -> str:
        info = self._run(EventType.FILE_CREATED, self.manager.create_file, path, overwrite)
        return f"Created '{info.name}'."

    def write_file(self, path: str, content: str, append: bool = False) -> str:
        info = self._run(EventType.FILE_WRITTEN, self.manager.write_file, path, content, append)
        verb = "Appended to" if append else "Written to"
        return f"{verb} '{info.name}' successfully."

    def read_file(self, path: str) -> str:
        return self._run(EventType.FILE_READ, self.manager.read_file, path)

    def delete_file(self, path: str) -> str:
        self._run(EventType.FILE_DELETED, self.manager.delete_file, path)
        return f"Deleted '{path}'."

    def rename(self, path: str, new_name: str) -> str:
        info = self._run(EventType.FILE_RENAMED, self.manager.rename, path, new_name)
        return f"Renamed to '{info.name}'."

    def move(self, source: str, destination: str) -> str:
        info = self._run(EventType.FILE_MOVED, self.manager.move, source, destination)
        return f"Moved to '{info.path}'."

    def copy(self, source: str, destination: str) -> str:
        info = self._run(EventType.FILE_COPIED, self.manager.copy, source, destination)
        return f"Copied to '{info.path}'."

    def list_directory(self, path: str = ".") -> List[Dict[str, object]]:
        infos = self._run(EventType.DIRECTORY_LISTED, self.manager.list_directory, path)
        return [info.to_dict() for info in infos]

    def search(self, pattern: str, path: str = ".") -> List[Dict[str, object]]:
        infos = self._run(EventType.FILE_SEARCHED, self.manager.search, pattern, path)
        return [info.to_dict() for info in infos]

    def file_info(self, path: str) -> Dict[str, object]:
        info = self._run(EventType.FILE_INFO_RETRIEVED, self.manager.file_info, path)
        return info.to_dict()

    # -- Agent Bus entry point (Day 2+) -----------------------------------------

    def handle_event(self, event: AgentEvent) -> Optional[AgentEvent]:
        """Placeholder dispatcher; wired up fully once Module 5 defines the
        File Agent's bus-facing event contract."""
        self.logger.debug("Received bus event: %s", event.event_type)
        return None

    # -- internal ------------------------------------------------------------------

    def _run(self, event_type: EventType, func, *args):
        try:
            result = func(*args)
        except FileAgentError as exc:
            self.status.last_error = str(exc)
            self._emit(EventType.FILE_OPERATION_FAILED, {"error": str(exc)})
            self.logger.error("File operation failed: %s", exc)
            raise
        self.status.operations_performed += 1
        self._emit(event_type, {"args": [str(a) for a in args]})
        return result

    def _emit(self, event_type: EventType, payload: Dict[str, object]) -> AgentEvent:
        event = AgentEvent(event_type=event_type, source_agent=self.config.agent_id, payload=payload)
        self._event_log.append(event)
        return event

    def get_event_log(self) -> List[AgentEvent]:
        return list(self._event_log)


# Maintain backward compatibility
FileAgentAPI = FileAgent
