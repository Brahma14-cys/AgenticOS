"""
report_generator.py
Utility to generate JSON test result files and compile the final Markdown Agent Behavior Report.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Any


def save_test_result(test_id: str, file_name: str, execution_time: float, status: str, details: Dict[str, Any], timestamp: str) -> None:
    """Saves test metrics and status into a JSON file."""
    output_dir = Path("agenticos/test_results")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    result_data = {
        "test_id": test_id,
        "execution_time_sec": execution_time,
        "status": status,
        "details": details,
        "timestamp": timestamp
    }
    
    with open(output_dir / file_name, "w", encoding="utf-8") as f:
        json.dump(result_data, f, indent=4)


def generate_markdown_report() -> str:
    """Compiles the JSON results and generates the final Agent_Behavior_Report.md."""
    results_dir = Path("agenticos/test_results")
    reports_dir = Path("agenticos/reports")
    reports_dir.mkdir(parents=True, exist_ok=True)
    
    # Read AG-401
    with open(results_dir / "workflow.json", "r", encoding="utf-8") as f:
        ag401 = json.load(f)
        
    # Read AG-402
    with open(results_dir / "permission.json", "r", encoding="utf-8") as f:
        ag402 = json.load(f)
        
    # Read AG-403
    with open(results_dir / "parallel.json", "r", encoding="utf-8") as f:
        ag403 = json.load(f)

    overall_result = "PASS" if (
        ag401["status"] == "PASS" and 
        ag402["status"] == "PASS" and 
        ag403["status"] == "PASS"
    ) else "FAIL"

    md_content = f"""# Agent Behavior Report

## AG-401
- **Status**: {ag401["status"]}
- **Execution Time**: {ag401["execution_time_sec"]:.4f} sec
- **Execution Order**: {", ".join(ag401["details"]["execution_order"])}
- **Result**: {ag401["details"]["message"]}

## AG-402
- **Status**: {ag402["status"]}
- **Security Response Time**: {ag402["execution_time_sec"]:.4f} sec
- **Blocked Operation**: {ag402["details"]["blocked_operation"]}
- **Result**: {ag402["details"]["message"]}

## AG-403
- **Status**: {ag403["status"]}
- **Parallel Execution Time**: {ag403["execution_time_sec"]:.4f} sec
- **Deadlocks**: {ag403["details"]["deadlocks"]}
- **Conflicts**: {ag403["details"]["conflicts"]}
- **Result**: {ag403["details"]["message"]}

---

## Overall Result: {overall_result}
"""
    with open(reports_dir / "Agent_Behavior_Report.md", "w", encoding="utf-8") as f:
        f.write(md_content)
        
    return overall_result
