"""
test_runner.py
Master runner script for Day 4 Multi-Agent Workflow Validation.
Executes AG-401, AG-402, and AG-403, and triggers report generation.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

# Insert project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import the test suites
from agenticos.tests.test_workflow import TestWorkflow
from agenticos.tests.test_permission import TestPermission
from agenticos.tests.test_parallel_agents import TestParallelAgents
from agenticos.utils.report_generator import generate_markdown_report


def run_all_tests():
    # Set environment variable so relative imports inside agents resolve
    sys.path.insert(0, str(Path.cwd()))
    
    suite = unittest.TestSuite()
    suite.addTest(TestWorkflow("test_complete_workflow"))
    suite.addTest(TestPermission("test_permission_denied"))
    suite.addTest(TestParallelAgents("test_parallel_execution"))
    
    runner = unittest.TextTestRunner(verbosity=0)
    runner.run(suite)
    
    # Generate the Markdown Report from JSON files
    overall_status = generate_markdown_report()
    
    # Print the required overall console format
    print(f"Overall:\n{overall_status}")
    print("=========================")


if __name__ == "__main__":
    run_all_tests()
