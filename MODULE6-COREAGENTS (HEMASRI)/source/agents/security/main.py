"""
main.py
Entry point for the Security Agent.

AgenticOS v0.1 Alpha - Module 6 (Core Agents)

Usage (run from the AgenticOS project root):
    python -m source.agents.security.main            # interactive REPL
    python -m source.agents.security.main --demo      # built-in demo
"""

from __future__ import annotations

import sys

from .api import SecurityAgentAPI
from .config import DEFAULT_CONFIG


def run_demo(agent: SecurityAgentAPI) -> None:
    """Exercise authorize() against benign, sensitive, and malicious commands."""
    print(f"\n{'=' * 60}\nAgenticOS Security Agent - Demo Mode\n{'=' * 60}")

    samples = [
        ("open chrome", "OPEN_APPLICATION"),
        ("shutdown system", "SYSTEM_SHUTDOWN"),
        ("delete file hello.txt", "DELETE_FILE"),
        ("rm -rf / everything", "UNKNOWN"),
        ("sudo reboot now", "SYSTEM_RESTART"),
    ]
    for command, intent in samples:
        result = agent.authorize(command, intent)
        verdict = "ALLOWED" if result.allowed else "BLOCKED"
        print(f"> {command}  [{intent}] -> {verdict} ({result.reason})")

    print("\naudit log ->")
    for record in agent.get_audit_log():
        print(" ", record)
    print("status ->", agent.health_check())
    print(f"{'-' * 60}\n")


def run_repl(agent: SecurityAgentAPI) -> None:
    """
    Interactive loop.
    Type `<intent>| <command>` to check authorization, or 'audit' / 'status' / 'exit'.
    """
    print(f"\n{'=' * 60}")
    print("AgenticOS Security Agent - Interactive Mode")
    print("Format: <INTENT>|<command text>   e.g. DELETE_FILE|delete file notes.txt")
    print("Also: audit | status | exit")
    print(f"{'=' * 60}\n")

    while True:
        try:
            raw = input("security> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not raw:
            continue

        lower = raw.lower()
        if lower in {"exit", "quit"}:
            break
        if lower == "status":
            print(agent.health_check())
            continue
        if lower == "audit":
            for record in agent.get_audit_log():
                print(record)
            continue
        if "|" in raw:
            intent, _, command = raw.partition("|")
            result = agent.authorize(command.strip(), intent.strip())
            print("ALLOWED" if result.allowed else "BLOCKED", "-", result.reason)
            continue

        print("Unrecognized input. Use <INTENT>|<command>, or 'audit' / 'status' / 'exit'.")


def main() -> int:
    agent = SecurityAgentAPI(config=DEFAULT_CONFIG)
    agent.start()
    try:
        if "--demo" in sys.argv:
            run_demo(agent)
        else:
            run_repl(agent)
    finally:
        agent.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
