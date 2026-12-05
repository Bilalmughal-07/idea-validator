"""Capture hosted M10 predictions for the held-out comparison set.

The endpoint is supplied at runtime through ``--url`` or ``M10_HOSTED_SCORER_URL``. Credentials
come only from ``M10_HOSTED_SCORER_TOKEN`` and are never written to the output. Every response is
preserved as raw JSON and invalid responses are recorded as invalid comparison rows later.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def _rows(path: Path) -> list[dict[str, object]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _payload(row: dict[str, object]) -> dict[str, object]:
    evidence_values = row["evidence_ids"]
    if not isinstance(evidence_values, list) or not evidence_values:
        raise ValueError("held-out row must contain an evidence ID")
    evidence_id = str(evidence_values[0])
    card_id = evidence_id.split(":", 1)[0]
    url = str(row["url"])
    return {
        "idea_id": str(row["idea_id"]),
        "run_id": f"m10-hosted-{row['idea_id']}-{row['dimension']}",
        "idea": str(row["idea"]),
        "profile": {
            "user_id": "m10-evaluation",
            "skills": ["software engineering"],
            "hours_per_week": 10,
            "weeks_available": 12,
            "team_size": 1,
            "compute": "laptop",
            "goal": "course_project",
            "interests": ["evidence-backed evaluation"],
        },
        "evidence": [
            {
                "evidence_id": evidence_id,
                "card_id": card_id,
                "quote": str(row["evidence"]),
                "source": "held-out-public-source",
                "url": url,
                "retrieved_at": datetime.now(UTC).isoformat(),
            }
        ],
        "rubric_version": "m10-dataset@v1",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--url", default=os.getenv("M10_HOSTED_SCORER_URL", ""))
    parser.add_argument("--timeout", type=float, default=30.0)
    args = parser.parse_args()
    if not args.url.startswith(("http://", "https://")):
        raise SystemExit("provide --url or M10_HOSTED_SCORER_URL using http or https")
    rows = [row for row in _rows(args.input) if row["split"] in {"validation", "test"}]
    token = os.getenv("M10_HOSTED_SCORER_TOKEN", "")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as output:
        for number, row in enumerate(rows, 1):
            payload = _payload(row)
            headers = {"content-type": "application/json", "accept": "application/json"}
            if token:
                headers["authorization"] = f"Bearer {token}"
            request = Request(
                args.url.rstrip("/") + "/score",
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            started = perf_counter()
            raw = ""
            error: str | None = None
            try:
                with urlopen(request, timeout=args.timeout) as response:  # noqa: S310
                    raw = response.read().decode("utf-8")
            except (HTTPError, URLError, TimeoutError, OSError, UnicodeError) as exc:
                error = f"{exc.__class__.__name__}: {exc}"
            output.write(
                json.dumps(
                    {
                        "case_id": f"{row['idea_id']}::{row['dimension']}",
                        "model": "hosted",
                        "raw_output": raw,
                        "error": error,
                        "latency_ms": (perf_counter() - started) * 1000,
                        "cost_usd": 0.0,
                        "cost_basis": "hosted scorer cost supplied separately",
                    },
                    sort_keys=True,
                )
                + "\n"
            )
            output.flush()
            print(f"hosted {number}/{len(rows)}", flush=True)


if __name__ == "__main__":
    main()
