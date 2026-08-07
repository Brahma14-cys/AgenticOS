"""
main.py
Entry point for the Application Agent.

AgenticOS v0.1 Alpha - Module 6 (Core Agents)
Satisfies AGENT-103: "Launch calculator" -> "Calculator opens."

Usage (run from the AgenticOS project root):
    python -m source.agents.application.main            # interactive REPL
    python -m source.agents.application.main --demo      # built-in demo
"""

from __future__ import annotations

import sys

from .api import ApplicationAgentAPI
from .config import DEFAULT_CONFIG
from .tasks import ApplicationAgentError


def run_demo(agent: ApplicationAgentAPI) -> None:
    """Exercise launch/list/close against the known application registry."""
    print(f"\n{'=' * 60}\nAgenticOS Application Agent - Demo Mode\n{'=' * 60}")

    for name in ("calculator", "terminal", "python3"):
        try:
            print(f"launch '{name}' ->", agent.launch(name))
        except ApplicationAgentError as exc:
            print(f"launch '{name}' -> {exc}")

    print("running apps ->", agent.list_running())
    print("status ->", agent.health_check())
    print(f"{'-' * 60}\n")


def run_repl(agent: ApplicationAgentAPI) -> None:
    """
    Interactive loop.
    Commands: launch <name> | close <name> | list | installed <name> | status | exit
    """
    print(f"\n{'=' * 60}")
    print("AgenticOS Application Agent - Interactive Mode")
    print("launch <name> | close <name> | list | installed <name> | status | exit")
    print(f"{'=' * 60}\n")

    while True:
        try:
            raw = input("application> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not raw:
            continue

        lower = raw.lower()
        try:
            if lower in {"exit", "quit"}:
                break
            elif lower == "status":
                print(agent.health_check())
            elif lower == "list":
                print(agent.list_running())
            elif lower.startswith("launch "):
                print(agent.launch(raw[len("launch "):].strip()))
            elif lower.startswith("close "):
                print(agent.close(raw[len("close "):].strip()))
            elif lower.startswith("installed "):
                name = raw[len("installed "):].strip()
                print(f"{name} installed: {agent.is_installed(name)}")
            else:
                print("Unrecognized command. Type a supported command or 'exit'.")
        except ApplicationAgentError as exc:
            print(f"Error: {exc}")


def main() -> int:
    agent = ApplicationAgentAPI(config=DEFAULT_CONFIG)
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
