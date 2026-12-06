"""Fill a reproducible baseline draft for the M10 review queue.

These values are model/deterministic drafts only. They deliberately remain
``hand_checked=false`` until a human accepts or corrects every row.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

RUBRIC_KEYWORDS = {
    "demand_pain": ("problem", "pain", "need", "customer", "cost", "demand"),
    "competition": ("competitor", "alternative", "market", "existing", "substitute", "crowded"),
    "differentiation": ("unique", "novel", "different", "gap", "advantage", "unserved"),
    "feasibility": ("build", "skill", "risk", "privacy", "learn", "prototype", "time"),
    "risk": ("build", "skill", "risk", "privacy", "learn", "prototype", "time"),
    "learning": ("build", "skill", "risk", "privacy", "learn", "prototype", "time"),
}


def draft_row(row: dict[str, Any]) -> dict[str, Any]:
    text = f"{row['idea']} {row['evidence']}".lower()
    keywords = RUBRIC_KEYWORDS[str(row["dimension"])]
    matched = tuple(keyword for keyword in keywords if keyword in text)
    coverage = len(matched) / len(keywords)
    score = round(min(5.0, 1.0 + coverage * 4.0), 4)
    confidence = round(min(0.95, 0.35 + 0.08 + coverage * 0.25), 4)
    draft = dict(row)
    draft.update(
        {
            "score": score,
            "confidence": confidence,
            "label_source": "deterministic_baseline_draft",
            "hand_checked": False,
            "reviewer": None,
            "reviewed_at": None,
            "reviewer_notes": (
                f"DRAFT ONLY: matched {len(matched)} of {len(keywords)} rubric terms "
                f"({', '.join(matched) if matched else 'none'}). Human must verify source support."
            ),
        }
    )
    return draft


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input", type=Path, default=Path("data/evaluation/m10_human_review_queue_60.jsonl")
    )
    parser.add_argument(
        "--output", type=Path, default=Path("data/evaluation/m10_human_review_queue_60_draft.jsonl")
    )
    args = parser.parse_args()
    rows = [
        json.loads(line)
        for line in args.input.read_text(encoding="utf-8").splitlines()
        if line
    ]
    drafts = [draft_row(row) for row in rows]
    args.output.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in drafts), encoding="utf-8"
    )
    print(
        json.dumps(
            {"rows": len(drafts), "hand_checked": sum(row["hand_checked"] for row in drafts)}
        )
    )


if __name__ == "__main__":
    main()
