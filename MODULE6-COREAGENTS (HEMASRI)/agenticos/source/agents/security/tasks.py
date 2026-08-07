"""
tasks.py
Business logic for the Security Agent: a policy layer that every
sensitive command passes through before it is allowed to execute, plus a
persistent audit trail of every decision made.

This is defense in depth on top of the File Agent's own path sandboxing
(PathEscapesWorkspaceError) - the Security Agent inspects the *raw* text
of a command for known-dangerous shell patterns regardless of how the
Intent Agent classified it, so a misclassification never becomes a
security hole.
"""

from __future__ import annotations

import json
import logging
import re
import threading
from datetime import datetime, timezone
from typing import Dict, List, Optional, Pattern

from .config import AgentConfig, DEFAULT_CONFIG
from .events import AuditRecord


class SecurityAgentError(Exception):
    """Base exception for all Security Agent errors."""


class AuditPersistenceError(SecurityAgentError):
    """Raised when the audit trail cannot be read or written."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# Raw-text patterns that are never acceptable, no matter which intent the
# command was classified as - catches shell-injection-style attempts that
# might otherwise ride along inside a file path or "remember" value.
DANGEROUS_PATTERNS: List[Pattern[str]] = [
    re.compile(r"rm\s+-rf\s+/", re.IGNORECASE),
    re.compile(r"\bsudo\b", re.IGNORECASE),
    re.compile(r"\bmkfs\b", re.IGNORECASE),
    re.compile(r"\bdd\s+if=", re.IGNORECASE),
    re.compile(r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:", re.IGNORECASE),  # fork bomb
    re.compile(r"\.\./\.\./", re.IGNORECASE),  # blatant path traversal
    re.compile(r"format\s+[a-z]:", re.IGNORECASE),  # Windows drive format
    re.compile(r"\bdel\s+/[fsq]\b", re.IGNORECASE),
]


class SecurityManager:
    """
    Authorizes commands before execution and maintains a persistent audit
    trail of every decision made (allowed or blocked).
    """

    def __init__(self, config: AgentConfig = DEFAULT_CONFIG, logger: Optional[logging.Logger] = None) -> None:
        self.config = config
        self.logger = logger or logging.getLogger(config.agent_name)
        self._lock = threading.RLock()
        self._audit_log: List[AuditRecord] = []
        self._load_audit_log()

    # -- persistence ---------------------------------------------------------

    def _load_audit_log(self) -> None:
        path = self.config.audit_path
        if not path.exists():
            self.logger.info("No existing audit log at %s; starting fresh", path)
            return
        try:
            with path.open("r", encoding="utf-8") as handle:
                raw = json.load(handle)
        except (json.JSONDecodeError, OSError) as exc:
            raise AuditPersistenceError(f"Failed to load audit log from {path}: {exc}") from exc

        with self._lock:
            self._audit_log = [AuditRecord.from_dict(item) for item in raw.get("audit_log", [])]
        self.logger.info("Loaded %d audit records", len(self._audit_log))

    def _persist(self) -> None:
        """Write the audit trail to disk. Caller must hold self._lock."""
        self.config.data_dir.mkdir(parents=True, exist_ok=True)
        payload = {"audit_log": [record.to_dict() for record in self._audit_log]}
        try:
            with self.config.audit_path.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, ensure_ascii=False)
        except OSError as exc:
            raise AuditPersistenceError(f"Failed to persist audit log to {self.config.audit_path}: {exc}") from exc

    # -- policy ----------------------------------------------------------------

    def _matches_dangerous_pattern(self, raw_text: str) -> Optional[str]:
        for pattern in DANGEROUS_PATTERNS:
            if pattern.search(raw_text):
                return pattern.pattern
        return None

    def authorize(self, raw_text: str, intent: str) -> "AuthorizationResult":
        """
        Decide whether a classified command may proceed to execution.

        Every call is recorded in the audit trail regardless of outcome.
        Blocking is based on raw-text pattern matching (defense in depth)
        rather than trusting the classified intent alone.
        """
        matched = self._matches_dangerous_pattern(raw_text)
        if matched:
            reason = f"Command matches blocked pattern ({matched})"
            self._record(raw_text, intent, "BLOCKED", reason)
            self.logger.warning("Blocked command '%s' (intent=%s): %s", raw_text, intent, reason)
            return AuthorizationResult(allowed=False, reason=reason, requires_audit=True)

        if intent in self.config.sensitive_intents:
            reason = f"Sensitive intent '{intent}' allowed with audit logging"
            self._record(raw_text, intent, "ALLOWED", reason)
            self.logger.info("Authorized sensitive command '%s' (intent=%s)", raw_text, intent)
            return AuthorizationResult(allowed=True, reason=reason, requires_audit=True)

        return AuthorizationResult(allowed=True, reason="No policy restrictions apply", requires_audit=False)

    def _record(self, command: str, intent: str, decision: str, reason: str) -> AuditRecord:
        record = AuditRecord(timestamp=_now(), command=command, intent=intent, decision=decision, reason=reason)
        with self._lock:
            self._audit_log.append(record)
            self._persist()
        return record

    def get_audit_log(self) -> List[AuditRecord]:
        with self._lock:
            return list(self._audit_log)

    def get_blocked_count(self) -> int:
        with self._lock:
            return sum(1 for record in self._audit_log if record.decision == "BLOCKED")


class AuthorizationResult:
    """Outcome of a single `authorize()` call."""

    __slots__ = ("allowed", "reason", "requires_audit")

    def __init__(self, allowed: bool, reason: str, requires_audit: bool) -> None:
        self.allowed = allowed
        self.reason = reason
        self.requires_audit = requires_audit

    def to_dict(self) -> Dict[str, object]:
        return {"allowed": self.allowed, "reason": self.reason, "requires_audit": self.requires_audit}
