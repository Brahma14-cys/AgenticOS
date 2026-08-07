"""
main.py
Entry point for the Memory Agent.

AgenticOS v0.1 Alpha - Module 6 (Core Agents)

Usage (run from the AgenticOS project root):
    python -m source.agents.memory.main            # interactive REPL
    python -m source.agents.memory.main --demo      # built-in demo
"""

from __future__ import annotations

import sys

from .api import MemoryAgentAPI
from .config import DEFAULT_CONFIG
from .tasks import MemoryNotFoundError


def run_demo(agent: MemoryAgentAPI) -> None:
    """Exercise save/recall/update/search against the memory store."""
    print(f"\n{'=' * 60}\nAgenticOS Memory Agent - Demo Mode\n{'=' * 60}")

    print(agent.remember("name", "Hema", "remember my name is hema"))
    print(agent.remember("like", "python", "remember I like python"))

    try:
        print("what is my name ->", agent.recall_value("name"))
    except MemoryNotFoundError as exc:
        print(exc)

    try:
        print("what do I like ->", agent.recall_value("like"))
    except MemoryNotFoundError as exc:
        print(exc)

    print(agent.update_value("like", "python and linux"))
    print("search 'python' ->", agent.search_memory("python"))
    print("status ->", agent.health_check())
    print(f"{'-' * 60}\n")


def run_repl(agent: MemoryAgentAPI) -> None:
    """
    Interactive loop.
    Commands: remember <key>=<value> | recall <key> | update <key>=<value>
              | delete <key> | search <query> | clear | status | exit
    """
    print(f"\n{'=' * 60}")
    print("AgenticOS Memory Agent - Interactive Mode")
    print("remember k=v | recall k | update k=v | delete k | search q | clear | status | exit")
    print(f"{'=' * 60}\n")

    while True:
        try:
            raw = input("memory> ").strip()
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
        if lower == "clear":
            print(agent.clear_memory())
            continue
        if lower.startswith("remember ") and "=" in raw:
            key, _, value = raw[len("remember "):].partition("=")
            print(agent.remember(key.strip(), value.strip(), raw))
            continue
        if lower.startswith("update ") and "=" in raw:
            key, _, value = raw[len("update "):].partition("=")
            try:
                print(agent.update_value(key.strip(), value.strip()))
            except MemoryNotFoundError as exc:
                print(exc)
            continue
        if lower.startswith("recall "):
            key = raw[len("recall "):].strip()
            try:
                print(agent.recall_value(key))
            except MemoryNotFoundError as exc:
                print(exc)
            continue
        if lower.startswith("delete "):
            key = raw[len("delete "):].strip()
            try:
                print(agent.delete_value(key))
            except MemoryNotFoundError as exc:
                print(exc)
            continue
        if lower.startswith("search "):
            query = raw[len("search "):].strip()
            print(agent.search_memory(query))
            continue

        print("Unrecognized command. Try: remember k=v | recall k | update k=v | delete k | search q | clear | status | exit")


def main() -> int:
    agent = MemoryAgentAPI(config=DEFAULT_CONFIG)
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
