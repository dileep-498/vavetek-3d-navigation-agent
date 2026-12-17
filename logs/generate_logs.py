
import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent
RESULT_FILES = [
    "result_A.json",
    "result_B.json",
    "result_B_clearance.json",
    "result_C.json",
]

log = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "source": "Recorded scenario result files",
    "scenarios": []
}

for filename in RESULT_FILES:
    path = ROOT / "results" / filename

    if not path.exists():
        raise FileNotFoundError(f"Missing scenario result: {path}")

    with open(path, encoding="utf-8") as file:
        result = json.load(file)

    scenario = {
        "result_file": filename,
        "scene_id": result.get("scene_id"),
        "status": result.get("status"),
        "requested_routes": result.get("requested_routes"),
        "generated_routes": len(result.get("routes", [])),
        "planning_attempts": result.get("attempts"),
        "max_attempts": result.get("max_attempts"),
        "recommended_route_id": result.get("recommended_route_id"),
        "tool_calls": [],
        "validation_outcomes": []
    }

    for entry in result.get("tool_history", []):
        scenario["tool_calls"].append({
            "step": entry.get("step"),
            "tool": entry.get("tool"),
            "arguments": entry.get("arguments"),
            "retry_count": entry.get("retry_count", 0)
        })

        tool_result = entry.get("result", {})

        if entry.get("tool") == "validate_routes":
            for validation in tool_result.get(
                "validation_results", []
            ):
                scenario["validation_outcomes"].append(validation)

    log["scenarios"].append(scenario)

output = ROOT / "logs" / "scenario_execution_log.json"

with open(output, "w", encoding="utf-8") as file:
    json.dump(log, file, indent=4)

print("Log generated:", output)
print("Scenarios recorded:", len(log["scenarios"]))

for scenario in log["scenarios"]:
    print(
        scenario["result_file"],
        "| Status:", scenario["status"],
        "| Routes:", scenario["generated_routes"],
        "| Attempts:", scenario["planning_attempts"]
    )
