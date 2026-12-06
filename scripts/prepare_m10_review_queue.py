"""Prepare a human-review queue without inventing labels.

The queue contains 60 real corpus-backed checks: ten cards multiplied by the six
M10 dimensions. Every score, confidence, and reviewer field is intentionally
blank until a human verifies the source and records a decision.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

DIMENSIONS = (
    "demand_pain",
    "competition",
    "differentiation",
    "feasibility",
    "risk",
    "learning",
)
TARGET_CARDS_BY_SOURCE = {"dev_to": 4, "github": 3, "hacker_news": 3}


def read_cards(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def select_cards(cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for card in cards:
        source = str(card.get("source", ""))
        if source in TARGET_CARDS_BY_SOURCE:
            grouped[source].append(card)

    selected: list[dict[str, Any]] = []
    for source, target in TARGET_CARDS_BY_SOURCE.items():
        candidates = sorted(grouped[source], key=lambda card: str(card["card_id"]))
        if len(candidates) < target:
            raise ValueError(f"source {source!r} has only {len(candidates)} cards")
        selected.extend(candidates[:target])
    return selected


def build_queue(cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    review_number = 1
    for card in cards:
        for dimension in DIMENSIONS:
            rows.append(
                {
                    "review_id": f"m10-review-{review_number:03d}",
                    "idea_id": f"corpus-{card['card_id']}",
                    "idea": card["title"],
                    "dimension": dimension,
                    "score": None,
                    "confidence": None,
                    "evidence_ids": [card["card_id"]],
                    "evidence": card.get("text") or card.get("summary") or card["title"],
                    "source": card["source"],
                    "url": card["url"],
                    "published_at": card.get("published_at"),
                    "rubric_version": "m10-human-review@v1",
                    "label_source": "human_pending",
                    "hand_checked": False,
                    "reviewer": None,
                    "reviewed_at": None,
                    "reviewer_notes": "",
                }
            )
            review_number += 1
    return rows


def write_markdown(rows: list[dict[str, Any]], output: Path) -> None:
    lines = [
        "# M10 human-review queue (60 checks)",
        "",
        (
            "These are real corpus-backed candidates, not completed labels. Verify the linked "
            "source, assign a score from 0–5, record confidence from 0–1, and add your "
            "reviewer identity/date. Do not set `hand_checked` to true until you have "
            "personally verified the item."
        ),
        "",
        "| # | Dimension | Idea | Source | Score (0–5) | Confidence (0–1) | Decision / notes |",
        "|---:|---|---|---|---:|---:|---|",
    ]
    for row in rows:
        idea = str(row["idea"]).replace("|", "\\|")
        lines.append(
            f"| {row['review_id'].rsplit('-', 1)[-1]} | `{row['dimension']}` | "
            f"[{idea}]({row['url']}) | `{row['source']}` |  |  |  |"
        )
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("data/local/corpus/cards.jsonl"))
    parser.add_argument(
        "--jsonl", type=Path, default=Path("data/evaluation/m10_human_review_queue_60.jsonl")
    )
    parser.add_argument(
        "--markdown", type=Path, default=Path("docs/evidence/M10_HUMAN_REVIEW_QUEUE_60.md")
    )
    args = parser.parse_args()

    rows = build_queue(select_cards(read_cards(args.input)))
    args.jsonl.parent.mkdir(parents=True, exist_ok=True)
    args.markdown.parent.mkdir(parents=True, exist_ok=True)
    with args.jsonl.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
    write_markdown(rows, args.markdown)
    print(json.dumps({"checks": len(rows), "cards": len({row['idea_id'] for row in rows})}))


if __name__ == "__main__":
    main()
