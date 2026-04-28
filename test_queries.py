"""
Industrial SQL Agent -- Test Suite
===================================
10 realistic test questions ranging from simple to complex.
Results are saved to results/test_results.md for the case study.

Usage:
    python3 test_queries.py
"""

import os
import time
from datetime import datetime

from agent import IndustrialSQLAgent

# --- Test Questions ---------------------------------------------------------
# Each question has a difficulty level and the question text.
# Simple: basic aggregation, single table
# Medium: JOINs, GROUP BY, date filtering
# Complex: correlations, multi-table analysis, subqueries

TEST_QUESTIONS = [
    # Simple (3 questions)
    {
        "id": 1,
        "difficulty": "Simple",
        "question": "What is the average temperature across all machines?",
    },
    {
        "id": 2,
        "difficulty": "Simple",
        "question": "How many maintenance records are there in total?",
    },
    {
        "id": 3,
        "difficulty": "Simple",
        "question": "List all machines and their tonnage",
    },

    # Medium (4 questions)
    {
        "id": 4,
        "difficulty": "Medium",
        "question": "Which machine had the highest defect rate last month?",
    },
    {
        "id": 5,
        "difficulty": "Medium",
        "question": "What is the total energy consumption per machine?",
    },
    {
        "id": 6,
        "difficulty": "Medium",
        "question": "Show me the top 5 most expensive maintenance events",
    },
    {
        "id": 7,
        "difficulty": "Medium",
        "question": "How many parts were produced during night shifts vs day shifts?",
    },

    # Complex (3 questions)
    {
        "id": 8,
        "difficulty": "Complex",
        "question": "Is there a correlation between high temperature (above 110C) and defect rate?",
    },
    {
        "id": 9,
        "difficulty": "Complex",
        "question": "Which technicians performed emergency repairs and how much did each cost in total?",
    },
    {
        "id": 10,
        "difficulty": "Complex",
        "question": "Compare average cycle time between Hydraulic and Servo press types",
    },
]


# --- Result Formatting ------------------------------------------------------

def format_sql_for_markdown(sql: str) -> str:
    """Wrap SQL in a markdown code block, handling edge cases."""
    if not sql or sql == "N/A" or sql == "Could not extract SQL query.":
        return "_No SQL extracted_"
    # Truncate very long SQL for the summary table
    return f"`{sql[:80]}...`" if len(sql) > 80 else f"`{sql}`"


def determine_status(result: dict) -> str:
    """Determine PASS/FAIL based on result quality."""
    if "Error" in result.get("result", ""):
        return "FAIL"
    if not result.get("safety_status", {}).get("is_safe", False):
        return "FAIL"
    if result.get("sql_query", "") in ("N/A", "Could not extract SQL query."):
        return "WARN"
    return "PASS"


def generate_markdown_report(results: list, total_time_ms: float) -> str:
    """Generate a full markdown report from test results."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    lines = []
    lines.append("# SQL Agent Test Results\n")
    lines.append(f"**Date**: {now}  ")
    lines.append(f"**Model**: gpt-4o-mini  ")
    lines.append(f"**Total Time**: {total_time_ms:,.0f}ms  ")
    lines.append(f"**Questions**: {len(results)}\n")

    # Summary statistics
    statuses = [determine_status(r) for r in results]
    pass_count = statuses.count("PASS")
    fail_count = statuses.count("FAIL")
    warn_count = statuses.count("WARN")
    lines.append(f"**Results**: {pass_count} PASS | {warn_count} WARN | {fail_count} FAIL\n")

    # Summary table
    lines.append("## Summary Table\n")
    lines.append("| # | Difficulty | Question | SQL Preview | Time (ms) | Status |")
    lines.append("|---|-----------|----------|-------------|-----------|--------|")

    for i, r in enumerate(results):
        q = r["question"]
        q_short = q[:40] + "..." if len(q) > 40 else q
        sql_preview = format_sql_for_markdown(r["sql_query"])
        status = determine_status(r)
        lines.append(
            f"| {i+1} | {TEST_QUESTIONS[i]['difficulty']} | {q_short} "
            f"| {sql_preview} | {r['execution_time_ms']} | {status} |"
        )

    lines.append("")

    # Detailed results
    lines.append("## Detailed Results\n")

    for i, r in enumerate(results):
        difficulty = TEST_QUESTIONS[i]["difficulty"]
        status = determine_status(r)
        lines.append(f"### Question {i+1} -- {difficulty}\n")
        lines.append(f"**Question**: {r['question']}  ")
        lines.append(f"**Status**: {status}  ")
        lines.append(f"**Time**: {r['execution_time_ms']}ms  ")
        lines.append(f"**Safety**: {r['safety_status']['message']}\n")

        # SQL
        sql = r.get("sql_query", "N/A")
        if sql and sql not in ("N/A", "Could not extract SQL query."):
            lines.append("**Generated SQL**:")
            lines.append(f"```sql\n{sql}\n```\n")
        else:
            lines.append(f"**Generated SQL**: {sql}\n")

        # Answer
        answer = r.get("result", "No answer")
        lines.append("**Answer**:")
        lines.append(f"> {answer}\n")
        lines.append("---\n")

    return "\n".join(lines)


# --- Main -------------------------------------------------------------------

def main():
    print("Industrial SQL Agent -- Test Suite")
    print("=" * 60)
    print(f"Running {len(TEST_QUESTIONS)} test questions...\n")

    # Initialize agent
    agent = IndustrialSQLAgent()

    # Run all questions
    results = []
    total_start = time.time()

    for tq in TEST_QUESTIONS:
        print(f"\n[{tq['id']}/{len(TEST_QUESTIONS)}] ({tq['difficulty']}) {tq['question']}")
        result = agent.ask(tq["question"])
        results.append(result)
        print("\n" + "-" * 60)

    total_time_ms = round((time.time() - total_start) * 1000, 1)

    # Generate report
    os.makedirs("results", exist_ok=True)
    report = generate_markdown_report(results, total_time_ms)

    report_path = "results/test_results.md"
    with open(report_path, "w") as f:
        f.write(report)

    # Print summary
    print("\n\n" + "=" * 60)
    print("Test Results Summary")
    print("=" * 60)
    print(f"{'#':<3} {'Difficulty':<10} {'Question':<42} {'Time':<10} {'Status':<6}")
    print("-" * 75)

    for i, r in enumerate(results):
        q_short = r["question"][:39] + "..." if len(r["question"]) > 42 else r["question"]
        status = determine_status(r)
        print(f"{i+1:<3} {TEST_QUESTIONS[i]['difficulty']:<10} {q_short:<42} {r['execution_time_ms']:<10} {status:<6}")

    print("-" * 75)
    print(f"Total time: {total_time_ms:,.0f}ms")

    statuses = [determine_status(r) for r in results]
    print(f"PASS: {statuses.count('PASS')} | WARN: {statuses.count('WARN')} | FAIL: {statuses.count('FAIL')}")
    print(f"\nReport saved to: {report_path}")


if __name__ == "__main__":
    main()
