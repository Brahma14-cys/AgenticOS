"""
tasks.py
Command parsing and intent classification logic for the Intent Agent.

Parser logic is intentionally kept separate from api.py so that:
  - it can be unit tested in isolation (Module 10, Day 4)
  - it can be reused by other agents that need lightweight intent
    classification without pulling in the full agent lifecycle/API.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

from .config import AgentConfig, DEFAULT_CONFIG
from .events import IntentType


@dataclass
class IntentResult:
    """Result of classifying a single raw user command."""

    raw_text: str
    intent: IntentType
    confidence: float
    entities: Dict[str, str] = field(default_factory=dict)
    matched_keyword: Optional[str] = None

    @property
    def is_known(self) -> bool:
        """True if the command resolved to anything other than UNKNOWN."""
        return self.intent is not IntentType.UNKNOWN


EntityExtractor = Callable[[str], Dict[str, str]]


def _extract_application_name(text: str) -> Dict[str, str]:
    """Pull the application name out of an OPEN_APPLICATION command."""
    pattern = r"^(?:open|launch|start|run)\s+(.+)$"
    match = re.search(pattern, text.strip(), flags=re.IGNORECASE)
    name = match.group(1).strip() if match else text.strip()
    return {"application_name": name}


def _extract_close_application(text: str) -> Dict[str, str]:
    """Pull the application name out of a CLOSE_APPLICATION command."""
    pattern = r"^(?:close|quit|kill)\s+(?:the\s+)?(.+)$"
    match = re.search(pattern, text.strip(), flags=re.IGNORECASE)
    name = match.group(1).strip() if match else text.strip()
    return {"application_name": name}


def _extract_file_path(text: str) -> Dict[str, str]:
    """Pull the file name/path out of an OPEN_FILE command."""
    pattern = r"(?:open|show|view)\s+(?:the\s+)?file\s+(.+)$"
    match = re.search(pattern, text.strip(), flags=re.IGNORECASE)
    path = match.group(1).strip() if match else ""
    return {"file_path": path}


def _extract_remember(text: str) -> Dict[str, str]:
    """
    Extract a key/value fact from a 'remember ...' command.
      "remember my name is hema"  -> key=name,  value=hema
      "remember I like python"    -> key=like,  value=python
      "remember the wifi password is 1234" -> key=note, value="the wifi..."
    """
    stripped = text.strip()

    match = re.search(r"remember(?:\s+that)?\s+my\s+(\w+)\s+is\s+(.+)", stripped, flags=re.IGNORECASE)
    if match:
        return {"key": match.group(1).strip(), "value": match.group(2).strip()}

    match = re.search(r"remember(?:\s+that)?\s+i\s+(\w+)\s+(.+)", stripped, flags=re.IGNORECASE)
    if match:
        return {"key": match.group(1).strip(), "value": match.group(2).strip()}

    match = re.search(r"remember(?:\s+that)?\s+(.+)", stripped, flags=re.IGNORECASE)
    if match:
        return {"key": "note", "value": match.group(1).strip()}

    return {"key": "note", "value": stripped}


def _extract_recall(text: str) -> Dict[str, str]:
    """
    Extract the fact key being asked about.
      "what is my name"  -> key=name
      "what's my name"   -> key=name
      "what do I like"   -> key=like
    """
    stripped = text.strip()

    match = re.search(r"what\s+is\s+my\s+(\w+)", stripped, flags=re.IGNORECASE)
    if match:
        return {"key": match.group(1).strip()}

    match = re.search(r"what'?s\s+my\s+(\w+)", stripped, flags=re.IGNORECASE)
    if match:
        return {"key": match.group(1).strip()}

    match = re.search(r"what\s+do\s+i\s+(\w+)", stripped, flags=re.IGNORECASE)
    if match:
        return {"key": match.group(1).strip()}

    return {"key": ""}


def _extract_create_file(text: str) -> Dict[str, str]:
    """Pull the file name/path out of a 'create file ...' command."""
    match = re.search(r"create(?:\s+a)?(?:\s+new)?\s+file\s+(.+)", text.strip(), flags=re.IGNORECASE)
    path = match.group(1).strip() if match else text.strip()
    return {"path": path}


def _extract_write_file(text: str) -> Dict[str, str]:
    """
    'write <content>' writes to the currently active file (tracked by the
    Intent Agent's orchestrator). 'write to <path>: <content>' targets an
    explicit file.
    """
    explicit = re.search(r"write\s+to\s+(\S+)\s*[:\-]\s*(.+)", text.strip(), flags=re.IGNORECASE)
    if explicit:
        return {"path": explicit.group(1).strip(), "content": explicit.group(2).strip()}

    match = re.search(r"write\s+(.+)", text.strip(), flags=re.IGNORECASE)
    content = match.group(1).strip() if match else ""
    return {"path": "", "content": content}


def _extract_read_file(text: str) -> Dict[str, str]:
    """Pull the file name/path out of a 'read ...' command."""
    match = re.search(r"read(?:\s+file)?\s+(.+)", text.strip(), flags=re.IGNORECASE)
    path = match.group(1).strip() if match else text.strip()
    return {"path": path}


def _extract_delete_file(text: str) -> Dict[str, str]:
    """Pull the file name/path out of a 'delete ...' command."""
    match = re.search(r"delete(?:\s+file)?\s+(.+)", text.strip(), flags=re.IGNORECASE)
    path = match.group(1).strip() if match else text.strip()
    return {"path": path}


def _extract_rename_file(text: str) -> Dict[str, str]:
    """Extract source and new name from a 'rename X to Y' command."""
    match = re.search(r"rename(?:\s+file)?\s+(.+?)\s+to\s+(.+)", text.strip(), flags=re.IGNORECASE)
    if match:
        return {"path": match.group(1).strip(), "new_name": match.group(2).strip()}
    return {"path": "", "new_name": ""}


def _extract_move_file(text: str) -> Dict[str, str]:
    """Extract source and destination from a 'move X to Y' command."""
    match = re.search(r"move(?:\s+file)?\s+(.+?)\s+to\s+(.+)", text.strip(), flags=re.IGNORECASE)
    if match:
        return {"source": match.group(1).strip(), "destination": match.group(2).strip()}
    return {"source": "", "destination": ""}


def _extract_copy_file(text: str) -> Dict[str, str]:
    """Extract source and destination from a 'copy X to Y' command."""
    match = re.search(r"copy(?:\s+file)?\s+(.+?)\s+to\s+(.+)", text.strip(), flags=re.IGNORECASE)
    if match:
        return {"source": match.group(1).strip(), "destination": match.group(2).strip()}
    return {"source": "", "destination": ""}


def _extract_search_file(text: str) -> Dict[str, str]:
    """Extract the search pattern from a 'search files for ...' or 'find ...' command."""
    match = re.search(
        r"(?:search(?:\s+files?)?(?:\s+for)?|find)\s+(.+)", text.strip(), flags=re.IGNORECASE
    )
    pattern = match.group(1).strip() if match else ""
    return {"pattern": pattern}


def _extract_file_info(text: str) -> Dict[str, str]:
    """Extract the target path from a 'file info about ...' command."""
    match = re.search(
        r"(?:file\s+)?info(?:\s+(?:about|for|on))?(?:\s+file)?\s+(.+)", text.strip(), flags=re.IGNORECASE
    )
    path = match.group(1).strip() if match else text.strip()
    return {"path": path}


class IntentRule:
    """A single matching rule mapping trigger phrases to an IntentType."""

    def __init__(
        self,
        intent: IntentType,
        keywords: List[str],
        entity_extractor: Optional[EntityExtractor] = None,
    ) -> None:
        self.intent = intent
        self.keywords = [k.lower() for k in keywords]
        self.entity_extractor = entity_extractor

    def match_score(self, normalized_text: str) -> Tuple[float, Optional[str]]:
        """
        Return the best (score, keyword) pair for this rule against text.

        Substring containment scores 1.0 (exact phrase match). Otherwise,
        fall back to a difflib similarity ratio so close phrasing (typos,
        word order) can still be recognized.
        """
        best_score = 0.0
        best_keyword: Optional[str] = None

        for keyword in self.keywords:
            # Word-boundary match, not raw substring - otherwise "start"
            # would false-positive inside "restart", "shutdown" inside
            # "shutdown" is fine, but e.g. "run" would match inside "brunch".
            pattern = r"\b" + re.escape(keyword) + r"\b"
            if re.search(pattern, normalized_text):
                return 1.0, keyword

            score = difflib.SequenceMatcher(None, keyword, normalized_text).ratio()
            if score > best_score:
                best_score = score
                best_keyword = keyword

        return best_score, best_keyword


class CommandParser:
    """
    Parses raw natural-language commands into structured IntentResult
    objects. Rule-based and independent of any transport/API concerns.

    Rules are checked in order; the highest-scoring rule wins. Rule order
    matters for ties (e.g. "open file report.pdf" should resolve to
    OPEN_FILE, not OPEN_APPLICATION, even though both match "open").
    """

    def __init__(self, config: AgentConfig = DEFAULT_CONFIG) -> None:
        self.config = config
        self.rules: List[IntentRule] = self._build_rules()

    def _build_rules(self) -> List[IntentRule]:
        return [
            # -- Memory Agent: REMEMBER_FACT ("remember") is distinctive
            # enough to never collide with anything else. --
            IntentRule(
                IntentType.REMEMBER_FACT,
                ["remember"],
                entity_extractor=_extract_remember,
            ),
            # -- System status intents are checked before RECALL_FACT: both
            # "what is my cpu usage" and "what is my name" start with "what
            # is my", so the more specific system-status phrase must win
            # the tie by being earlier in this list. --
            IntentRule(
                IntentType.GET_CPU_USAGE,
                ["cpu usage", "cpu load", "processor usage", "how much cpu"],
            ),
            IntentRule(
                IntentType.GET_MEMORY_USAGE,
                ["memory usage", "ram usage", "how much memory", "how much ram"],
            ),
            IntentRule(
                IntentType.GET_DISK_USAGE,
                ["disk usage", "storage usage", "how much disk", "disk space"],
            ),
            IntentRule(
                IntentType.GET_NETWORK_STATUS,
                ["network status", "internet status", "network speed", "am i online"],
            ),
            IntentRule(
                IntentType.RECALL_FACT,
                ["what is my", "whats my", "what do i"],
                entity_extractor=_extract_recall,
            ),
            # -- File Agent intents (checked before OPEN_FILE/OPEN_APPLICATION
            # so multi-word phrases like "create file" win ties over "open") --
            IntentRule(
                IntentType.CREATE_FILE,
                ["create file", "create a file", "create new file"],
                entity_extractor=_extract_create_file,
            ),
            IntentRule(
                IntentType.RENAME_FILE,
                ["rename file", "rename"],
                entity_extractor=_extract_rename_file,
            ),
            IntentRule(
                IntentType.MOVE_FILE,
                ["move file", "move"],
                entity_extractor=_extract_move_file,
            ),
            IntentRule(
                IntentType.COPY_FILE,
                ["copy file", "copy"],
                entity_extractor=_extract_copy_file,
            ),
            IntentRule(
                IntentType.SEARCH_FILE,
                ["search files", "search file", "search for", "find"],
                entity_extractor=_extract_search_file,
            ),
            IntentRule(
                IntentType.FILE_INFO,
                ["file info", "info about file", "info about"],
                entity_extractor=_extract_file_info,
            ),
            IntentRule(
                IntentType.LIST_FILES,
                ["list files", "list directory", "show files"],
            ),
            IntentRule(
                IntentType.WRITE_FILE,
                ["write to", "write"],
                entity_extractor=_extract_write_file,
            ),
            IntentRule(
                IntentType.READ_FILE,
                ["read file", "read"],
                entity_extractor=_extract_read_file,
            ),
            IntentRule(
                IntentType.DELETE_FILE,
                ["delete file", "delete"],
                entity_extractor=_extract_delete_file,
            ),
            IntentRule(
                IntentType.OPEN_FILE,
                ["open file", "show file", "view file", "open the file"],
                entity_extractor=_extract_file_path,
            ),
            # -- Device Agent: "detect hardware" is distinctive enough to
            # never collide with the generic system-status or application
            # rules, but is still listed ahead of OPEN_APPLICATION so a
            # future overlapping phrase can't accidentally win the tie. --
            IntentRule(
                IntentType.DETECT_HARDWARE,
                ["detect hardware", "check hardware", "hardware info", "hardware details", "system specs"],
            ),
            # -- Application Agent: CLOSE_APPLICATION before the generic
            # OPEN_APPLICATION rule so "close chrome" can never be read as
            # opening anything. --
            IntentRule(
                IntentType.CLOSE_APPLICATION,
                ["close", "quit", "kill"],
                entity_extractor=_extract_close_application,
            ),
            IntentRule(
                IntentType.OPEN_APPLICATION,
                ["open", "launch", "start", "run"],
                entity_extractor=_extract_application_name,
            ),
            IntentRule(
                IntentType.SYSTEM_SHUTDOWN,
                ["shutdown", "shut down", "power off", "turn off system", "turn off the system"],
            ),
            IntentRule(
                IntentType.SYSTEM_RESTART,
                ["restart", "reboot", "reset system"],
            ),
        ]

    @staticmethod
    def _normalize(text: str) -> str:
        """Lowercase, strip punctuation, and collapse whitespace."""
        text = text.strip().lower()
        text = re.sub(r"[^a-z0-9\s]", "", text)
        text = re.sub(r"\s+", " ", text)
        return text

    def parse(self, raw_text: str) -> IntentResult:
        """
        Classify raw_text into an IntentResult.

        Matching strategy:
          1. Exact/substring keyword match -> confidence 1.0
          2. Fuzzy match via difflib.SequenceMatcher -> confidence = ratio
          3. The highest-scoring rule wins, provided it clears
             `config.fuzzy_match_threshold`; otherwise -> UNKNOWN.
        """
        if not raw_text or not raw_text.strip():
            return IntentResult(raw_text=raw_text, intent=IntentType.UNKNOWN, confidence=0.0)

        normalized = self._normalize(raw_text)

        best_intent = IntentType.UNKNOWN
        best_score = 0.0
        best_keyword: Optional[str] = None
        best_rule: Optional[IntentRule] = None

        for rule in self.rules:
            score, keyword = rule.match_score(normalized)
            if score > best_score:
                best_score = score
                best_intent = rule.intent
                best_keyword = keyword
                best_rule = rule

        if best_score < self.config.fuzzy_match_threshold:
            return IntentResult(
                raw_text=raw_text,
                intent=IntentType.UNKNOWN,
                confidence=round(best_score, 3),
            )

        entities: Dict[str, str] = {}
        if best_rule is not None and best_rule.entity_extractor is not None:
            entities = best_rule.entity_extractor(raw_text)

        return IntentResult(
            raw_text=raw_text,
            intent=best_intent,
            confidence=round(best_score, 3),
            entities=entities,
            matched_keyword=best_keyword,
        )
