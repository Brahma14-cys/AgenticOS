"""
main.py
Entry point for the Network Agent.

AgenticOS v0.1 Alpha - Module 6 (Core Agents)

Usage (run from the AgenticOS project root):
    python -m source.agents.network.main            # interactive REPL
    python -m source.agents.network.main --demo      # built-in demo
"""

from __future__ import annotations

import sys

from .api import NetworkAgentAPI
from .config import DEFAULT_CONFIG
from .tasks import NetworkAgentError


def run_demo(agent: NetworkAgentAPI) -> None:
    """Report connectivity, interfaces, and throughput."""
    print(f"\n{'=' * 60}\nAgenticOS Network Agent - Demo Mode\n{'=' * 60}")

    print(agent.get_network_status())
    print("status ->", agent.health_check())
    print(f"{'-' * 60}\n")


def run_repl(agent: NetworkAgentAPI) -> None:
    """
    Interactive loop.
    Commands: status | online | health | exit
    """
    print(f"\n{'=' * 60}")
    print("AgenticOS Network Agent - Interactive Mode")
    print("status | online | health | exit")
    print(f"{'=' * 60}\n")

    while True:
        try:
            raw = input("network> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not raw:
            continue
        try:
            if raw in {"exit", "quit"}:
                break
            elif raw == "health":
                print(agent.health_check())
            elif raw == "status":
                print(agent.get_network_status())
            elif raw == "online":
                print(agent.is_online())
            else:
                print("Unrecognized command. Type a supported command or 'exit'.")
        except NetworkAgentError as exc:
            print(f"Error: {exc}")


def main() -> int:
    agent = NetworkAgentAPI(config=DEFAULT_CONFIG)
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
