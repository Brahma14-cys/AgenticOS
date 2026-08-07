"""
main.py — Entrypoint for AgenticOS Core

Run directly for local testing:
    python3 main.py

This is also what systemd's agentic-core.service points ExecStart at.
"""
import os
import sys

SOURCE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if SOURCE_DIR not in sys.path:
    sys.path.insert(0, SOURCE_DIR)


import argparse
from agentic_core import AgenticCore


def main():
    parser = argparse.ArgumentParser(description="AgenticOS Core Service")
    parser.add_argument(
        "--config",
        default=None,
        help="Path to agentic.conf (defaults to configs/agentic.conf)",
    )
    args = parser.parse_args()

    core = AgenticCore(config_path=args.config)
    core.run_forever()


if __name__ == "__main__":
    main()
