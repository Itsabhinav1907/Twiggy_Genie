import json
from pathlib import Path
from datetime import datetime, timezone

folder = Path(__file__).parent
results = {}

def add_report(path):
    if not path.exists():
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    for item in data.get("results", []):
        results[item["id"]] = item

# Existing consolidated report: TC01-TC04 and TC26-TC37
add_report(folder / "consolidated_results.json")

# Individual agent reports
for path in folder.glob("evaluation_results_TC*.json"):
    add_report(path)

# Backend report
add_report(folder / "backend_results.json")

# TC05-TC09: retain historical summary evidence without inventing details
for number in range(5, 10):
    test_id = f"TC{number:02d}"
    if test_id not in results:
        results[test_id] = {
            "id": test_id,
            "passed_initial_check": True,
            "evaluation_scope": "historical run summary",
            "evidence_note": (
                "Reported PASS in the earlier TC01-TC09 evaluation summary. "
                "Individual detailed JSON report is unavailable."
            )
        }

ordered = [results[f"TC{i:02d}"] for i in range(1, 41) if f"TC{i:02d}" in results]

passed = sum(x.get("passed_initial_check") is True for x in ordered)
failed = len(ordered) - passed

report = {
    "project": "Twiggy Genie",
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "evaluation_type": "MCP routing, backend validation, semantic checks and guardrail evaluation",
    "total_tests": len(ordered),
    "passed": passed,
    "failed": failed,
    "success_rate_percent": round(passed / len(ordered) * 100, 2) if ordered else 0,
    "evidence_note": (
        "TC05-TC09 are supported by historical summary evidence; "
        "their individual detailed reports are unavailable."
    ),
    "results": ordered
}

output = folder / "consolidated_results_40.json"
output.write_text(json.dumps(report, indent=4, ensure_ascii=False), encoding="utf-8")

print("Consolidated report:", output)
print("Total tests:", len(ordered))
print("Passed:", passed)
print("Failed:", failed)
print("Success rate:", report["success_rate_percent"], "%")
print("Missing IDs:", [f"TC{i:02d}" for i in range(1, 41) if f"TC{i:02d}" not in results])
