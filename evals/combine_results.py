
import json
from pathlib import Path
from datetime import datetime, timezone

EVAL_DIR = Path(__file__).parent

BATCH_FILES = [
    EVAL_DIR / "batch1_results.json",
    EVAL_DIR / "batch2_results.json",
    EVAL_DIR / "backend_results.json",
]

all_results = []
seen_ids = set()

for file_path in BATCH_FILES:
    with file_path.open("r", encoding="utf-8") as file:
        report = json.load(file)

    for result in report.get("results", []):
        test_id = result.get("id")

        if not test_id:
            raise ValueError(f"Missing test ID in {file_path}")

        if test_id in seen_ids:
            raise ValueError(f"Duplicate test ID: {test_id}")

        seen_ids.add(test_id)
        all_results.append(result)

total = len(all_results)
def is_test_passed(result):
    return (
        result.get("passed_initial_check") is True
        and all(result.get("semantic_checks", {}).values())
        and not result.get("execution_errors")
    )

passed = sum(1 for r in all_results if is_test_passed(r))
failed = total - passed

latencies = [
    r["latency_seconds"]
    for r in all_results
    if isinstance(r.get("latency_seconds"), (int, float))
    and r["latency_seconds"] >= 0
]

tool_calls = sum(
    len(r.get("actual_tool_calls", []))
    for r in all_results
)

category_summary = {}

for result in all_results:
    category = result.get("category", "uncategorized")

    if category not in category_summary:
        category_summary[category] = {
            "total": 0,
            "passed": 0,
            "failed": 0,
        }

    category_summary[category]["total"] += 1

    if is_test_passed(result):
        category_summary[category]["passed"] += 1
    else:
        category_summary[category]["failed"] += 1


for stats in category_summary.values():
    stats["success_rate_percent"] = round(
        stats["passed"] / stats["total"] * 100, 2
    )

# Gemini usage metrics
total_gemini_requests = sum(
    r.get("gemini_requests", 0)
    for r in all_results
)

total_prompt_tokens = sum(
    r.get("token_usage", {}).get("prompt_tokens", 0)
    for r in all_results
)

total_completion_tokens = sum(
    r.get("token_usage", {}).get("completion_tokens", 0)
    for r in all_results
)

total_tokens = sum(
    r.get("token_usage", {}).get("total_tokens", 0)
    for r in all_results
)

# Gemini 3.8 Flash standard paid-tier pricing (USD)
INPUT_PRICE_PER_MILLION = 0.75
OUTPUT_PRICE_PER_MILLION = 3.75

estimated_cost_usd = (
    total_prompt_tokens * INPUT_PRICE_PER_MILLION
    + total_completion_tokens * OUTPUT_PRICE_PER_MILLION
) / 1_000_000

combined_report = {
    "project": "Twiggy Genie",
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "total_tests": total,
    "passed": passed,
    "failed": failed,
    "success_rate_percent": round(
        passed / total * 100, 2
    ) if total else 0,
    "average_latency_seconds": round(
        sum(latencies) / len(latencies), 3
    ) if latencies else 0,
    "total_tool_calls": tool_calls,
    "average_mcp_calls_per_test": round(
        tool_calls / total, 2
    ) if total else 0,
    "category_summary": category_summary,
    "results": all_results,
    "total_gemini_requests": total_gemini_requests,
    "total_prompt_tokens": total_prompt_tokens,
    "total_completion_tokens": total_completion_tokens,
    "total_tokens": total_tokens,
    "model_name": "gemini-3.6-flash",
    "pricing_tier": "standard_paid_tier_reference",
    "input_price_per_million_usd": INPUT_PRICE_PER_MILLION,
    "output_price_per_million_usd": OUTPUT_PRICE_PER_MILLION,
    "estimated_cost_usd": round(estimated_cost_usd, 8),
}

output_path = EVAL_DIR / "consolidated_results.json"

with output_path.open("w", encoding="utf-8") as file:
    json.dump(combined_report, file, indent=4, ensure_ascii=False)

print("\nCONSOLIDATED EVALUATION REPORT")
print("=" * 35)
print(f"Total tests: {total}")
print(f"Passed: {passed}")
print(f"Failed: {failed}")
print(f"Success rate: {combined_report['success_rate_percent']}%")
print(f"Average latency: {combined_report['average_latency_seconds']} seconds")
print(f"Total tool calls: {tool_calls}")
print(f"Saved to: {output_path}")
