"""
main.py
Entry point for the File Agent.

AgenticOS v0.1 Alpha - Module 6 (Core Agents)

Usage (run from the AgenticOS project root):
    python -m source.agents.file.main            # interactive REPL
    python -m source.agents.file.main --demo      # built-in demo
"""

from __future__ import annotations

import sys

from .api import FileAgentAPI
from .config import DEFAULT_CONFIG
from .tasks import FileAgentError


def run_demo(agent: FileAgentAPI) -> None:
    """Exercise create/write/read/rename/copy/search/info against the workspace."""
    print(f"\n{'=' * 60}\nAgenticOS File Agent - Demo Mode\n{'=' * 60}")

    print(agent.create_file("hello.txt", overwrite=True))
    print(agent.write_file("hello.txt", "Hello World"))
    print("read hello.txt ->", agent.read_file("hello.txt"))
    print("list files ->", [entry["name"] for entry in agent.list_directory(".")])
    print(agent.rename("hello.txt", "greeting.txt"))
    print(agent.copy("greeting.txt", "greeting_backup.txt"))
    print("search 'greeting' ->", [entry["name"] for entry in agent.search("greeting")])
    print("file info ->", agent.file_info("greeting.txt"))
    print("status ->", agent.health_check())
    print(f"{'-' * 60}\n")


def run_repl(agent: FileAgentAPI) -> None:
    """
    Interactive loop.
    Commands: create <path> | write <path>|<content> | read <path> | delete <path>
              rename <path>|<new_name> | move <src>|<dst> | copy <src>|<dst>
              list [path] | search <pattern> | info <path> | status | exit
    """
    print(f"\n{'=' * 60}")
    print("AgenticOS File Agent - Interactive Mode")
    print("create <path> | write <path>|<content> | read <path> | delete <path>")
    print("rename <path>|<new_name> | move <src>|<dst> | copy <src>|<dst>")
    print("list [path] | search <pattern> | info <path> | status | exit")
    print(f"{'=' * 60}\n")

    while True:
        try:
            raw = input("file> ").strip()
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
            elif lower.startswith("create "):
                print(agent.create_file(raw[len("create "):].strip()))
            elif lower.startswith("write "):
                path, _, content = raw[len("write "):].partition("|")
                print(agent.write_file(path.strip(), content.strip()))
            elif lower.startswith("read "):
                print(agent.read_file(raw[len("read "):].strip()))
            elif lower.startswith("delete "):
                print(agent.delete_file(raw[len("delete "):].strip()))
            elif lower.startswith("rename "):
                path, _, new_name = raw[len("rename "):].partition("|")
                print(agent.rename(path.strip(), new_name.strip()))
            elif lower.startswith("move "):
                src, _, dst = raw[len("move "):].partition("|")
                print(agent.move(src.strip(), dst.strip()))
            elif lower.startswith("copy "):
                src, _, dst = raw[len("copy "):].partition("|")
                print(agent.copy(src.strip(), dst.strip()))
            elif lower == "list" or lower.startswith("list "):
                target = raw[len("list "):].strip() if lower.startswith("list ") else "."
                print([entry["name"] for entry in agent.list_directory(target)])
            elif lower.startswith("search "):
                print([entry["name"] for entry in agent.search(raw[len("search "):].strip())])
            elif lower.startswith("info "):
                print(agent.file_info(raw[len("info "):].strip()))
            else:
                print("Unrecognized command. Type a supported command or 'exit'.")
        except FileAgentError as exc:
            print(f"Error: {exc}")


def main() -> int:
    agent = FileAgentAPI(config=DEFAULT_CONFIG)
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
