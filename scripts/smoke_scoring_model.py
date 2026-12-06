"""Confirm the staged fine-tuned scorer serves a real held-out example."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

POD_CHECK = """
import json
import sys
import time
from urllib.request import Request, urlopen

base = "http://127.0.0.1:8000"
for endpoint in ("health", "ready", "model-status"):
    with urlopen(f"{base}/{endpoint}", timeout=10) as response:
        status = json.load(response)
assert status["primary_configured"] is True, status
payload = json.load(sys.stdin)
request = Request(base + "/score", data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json"})
start = time.monotonic()
with urlopen(request, timeout=150) as response:
    result = json.load(response)
assert result["backend"] == "fine-tuned-lora@m10" and not result["fallback_used"], result
scores = result["scores"]
assert len(scores) == len({score["dimension"] for score in scores}) == 6, result
allowed = {item["evidence_id"] for item in payload["evidence"]}
assert all(score["evidence_ids"] and set(score["evidence_ids"]) <= allowed for score in scores)
print(json.dumps({"primary": status, "score_count": len(scores),
                  "scores": {score["dimension"]: score["score"] for score in scores},
                  "valid_citations": True, "latency_seconds": round(time.monotonic() - start, 3)}))
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", required=True)
    args = parser.parse_args()
    dataset = Path("data/evaluation/scoring_examples_real.jsonl")
    with dataset.open(encoding="utf-8") as handle:
        row = next(row for row in map(json.loads, handle) if row["split"] == "validation")
    evidence_id = row["evidence_ids"][0]
    payload = {
        "idea_id": "m10-smoke",
        "run_id": "m10-smoke",
        "idea": row["idea"],
        "profile": {
            "user_id": "m10-smoke", "goal": "portfolio", "hours_per_week": 10,
            "weeks_available": 8, "team_size": 1, "skills": ["TypeScript"], "compute": "laptop",
        },
        "evidence": [{
            "evidence_id": evidence_id,
            "card_id": evidence_id,
            "quote": row["evidence"],
            "source": row["source"],
            "url": row["url"],
            "retrieved_at": row["published_at"],
        }],
    }
    subprocess.run(
        [
            "kubectl", "--context", args.context, "-n", "idea-validator", "exec", "-i",
            "deployment/scoring", "--", "python", "-c", POD_CHECK,
        ],
        input=json.dumps(payload), encoding="utf-8", timeout=180, check=True,
    )


if __name__ == "__main__":
    main()
