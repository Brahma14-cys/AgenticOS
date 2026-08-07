# Day 4 — AgenticOS Multi-Agent Behavior and Workflow Testing

This directory contains the Day 4 QA tests and validation framework for the Hema Shri Core Agents.

## Running the Tests

To run the complete test suite, execute the `test_runner.py` script from the project root:

```bash
# Set PYTHONPATH to root and run the master script
$env:PYTHONPATH="."
python agenticos/test_runner.py
```

## Test Structure

- **`tests/test_workflow.py` (AG-401)**: Validates the end-to-end user request pipeline (`Intent Agent` -> `File Agent` -> `Memory Agent` -> `Application Agent`) in order.
- **`tests/test_permission.py` (AG-402)**: Tests authorization protection by attempting to access `/etc/passwd` and verifying the `Security Agent` blocks it.
- **`tests/test_parallel_agents.py` (AG-403)**: Executes multiple agents concurrently via thread pools to guarantee thread safety, lock integrity, and lack of deadlocks.

## Outputs Generated

- **`reports/Agent_Behavior_Report.md`**: Markdown summary of the execution results and order.
- **`logs/`**: Operations logs trace (`workflow.log`, `permission.log`, `parallel.log`).
- **`test_results/`**: Structured JSON files recording stats (`workflow.json`, `permission.json`, `parallel.json`).
