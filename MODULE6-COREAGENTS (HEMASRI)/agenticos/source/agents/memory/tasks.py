"""
tasks.py
Business logic for the Memory Agent: persistence, storage, and retrieval.

Two kinds of state are kept, both persisted into a single memory.json:
  - `facts`:   a key/value store for things explicitly remembered
               ("remember my name is hema" -> facts["name"] = "hema").
  - `history`: an append-only log of every command routed through the
               agent, in the exact {timestamp, command, intent, response}
               format required by the project spec.
"""

from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timezone
from typing import Dict, List, Optional

from .config import AgentConfig, DEFAULT_CONFIG
from .events import FactEntry, HistoryEntry


class MemoryAgentError(Exception):
    """Base exception for all Memory Agent errors."""


class MemoryNotFoundError(MemoryAgentError):
    """Raised when a requested fact key does not exist."""


class MemoryPersistenceError(MemoryAgentError):
    """Raised when memory.json cannot be read or written."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class MemoryManager:
    """
    Owns all memory state for the Memory Agent and keeps it durable across
    process restarts by mirroring every mutation to memory.json.
    """

    def __init__(self, config: AgentConfig = DEFAULT_CONFIG, logger: Optional[logging.Logger] = None) -> None:
        self.config = config
        self.logger = logger or logging.getLogger(config.agent_name)
        self._lock = threading.RLock()
        self._facts: Dict[str, FactEntry] = {}
        self._history: List[HistoryEntry] = []
        self.load_memory()

    # -- persistence ---------------------------------------------------------

    def load_memory(self) -> None:
        """Load facts and history from memory.json, if present."""
        path = self.config.memory_path
        if not path.exists():
            self.logger.info("No existing memory file at %s; starting fresh", path)
            return

        try:
            with path.open("r", encoding="utf-8") as handle:
                raw = json.load(handle)
        except (json.JSONDecodeError, OSError) as exc:
            raise MemoryPersistenceError(f"Failed to load memory from {path}: {exc}") from exc

        with self._lock:
            self._facts = {
                key: FactEntry.from_dict(value) for key, value in raw.get("facts", {}).items()
            }
            self._history = [HistoryEntry.from_dict(item) for item in raw.get("history", [])]

        self.logger.info("Loaded %d facts and %d history entries", len(self._facts), len(self._history))

    def _persist(self) -> None:
        """Write current state to memory.json. Caller must hold self._lock."""
        self.config.data_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "facts": {key: entry.to_dict() for key, entry in self._facts.items()},
            "history": [entry.to_dict() for entry in self._history],
        }
        try:
            with self.config.memory_path.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, ensure_ascii=False)
        except OSError as exc:
            raise MemoryPersistenceError(
                f"Failed to persist memory to {self.config.memory_path}: {exc}"
            ) from exc

    # -- history ---------------------------------------------------------------

    def log_command(self, command: str, intent: str, response: str) -> HistoryEntry:
        """Append a processed command to the history log and persist it."""
        entry = HistoryEntry(timestamp=_now(), command=command, intent=intent, response=response)
        with self._lock:
            self._history.append(entry)
            self._persist()
        return entry

    def get_history(self) -> List[HistoryEntry]:
        with self._lock:
            return list(self._history)

    # -- facts: remember / recall -----------------------------------------------

    def save_memory(self, key: str, value: str, source_command: str = "") -> FactEntry:
        """Store or overwrite a fact under `key`."""
        normalized_key = key.strip().lower()
        entry = FactEntry(key=normalized_key, value=value.strip(), timestamp=_now(), source_command=source_command)
        with self._lock:
            self._facts[normalized_key] = entry
            self._persist()
        self.logger.info("Saved fact: %s = %s", normalized_key, value)
        return entry

    def recall(self, key: str) -> FactEntry:
        """Retrieve a fact by key. Raises MemoryNotFoundError if absent."""
        normalized_key = key.strip().lower()
        with self._lock:
            entry = self._facts.get(normalized_key)
        if entry is None:
            raise MemoryNotFoundError(f"No memory found for '{key}'")
        return entry

    def update(self, key: str, value: str) -> FactEntry:
        """Update an existing fact's value. Raises MemoryNotFoundError if absent."""
        normalized_key = key.strip().lower()
        with self._lock:
            if normalized_key not in self._facts:
                raise MemoryNotFoundError(f"No memory found for '{key}'")
            existing = self._facts[normalized_key]
            updated = FactEntry(
                key=normalized_key,
                value=value.strip(),
                timestamp=_now(),
                source_command=existing.source_command,
            )
            self._facts[normalized_key] = updated
            self._persist()
        self.logger.info("Updated fact: %s = %s", normalized_key, value)
        return updated

    def delete(self, key: str) -> None:
        """Delete a fact by key. Raises MemoryNotFoundError if absent."""
        normalized_key = key.strip().lower()
        with self._lock:
            if normalized_key not in self._facts:
                raise MemoryNotFoundError(f"No memory found for '{key}'")
            del self._facts[normalized_key]
            self._persist()
        self.logger.info("Deleted fact: %s", normalized_key)

    def search(self, query: str) -> Dict[str, List[Dict[str, str]]]:
        """Case-insensitive substring search across facts and history."""
        needle = query.strip().lower()
        with self._lock:
            fact_hits = [
                entry.to_dict()
                for entry in self._facts.values()
                if needle in entry.key.lower() or needle in entry.value.lower()
            ]
            history_hits = [
                entry.to_dict()
                for entry in self._history
                if needle in entry.command.lower() or needle in entry.response.lower()
            ]
        return {"facts": fact_hits, "history": history_hits}

    def clear(self) -> None:
        """Erase all facts and history, and persist the empty state."""
        with self._lock:
            self._facts.clear()
            self._history.clear()
            self._persist()
        self.logger.info("Memory cleared")

    def get_all(self) -> Dict[str, List[Dict[str, str]]]:
        with self._lock:
            return {
                "facts": [entry.to_dict() for entry in self._facts.values()],
                "history": [entry.to_dict() for entry in self._history],
            }
