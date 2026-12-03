"""Build a deterministic M7 trend report from a collected JSONL snapshot."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from typing import Any

from services.collection.src.ingestion import CardRecord
from services.collection.src.tagging import infer_niche_tags
from services.retrieval.src.trends import TrendAnalyzer

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "local" / "corpus" / "cards.jsonl"
DEFAULT_OUTPUT = ROOT / "data" / "local" / "corpus" / "trend-report.json"
DEFAULT_NICHES = (
    "education",
    "health",
    "climate",
    "fintech",
    "productivity",
    "security",
    "data",
    "developer_tools",
    "accessibility",
    "commerce",
    "general",
)


def load_records(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError(f"record at line {line_number} is not an object")
            records.append(value)
    return records


def records_to_cards(records: list[dict[str, Any]]) -> list[CardRecord]:
    cards: list[CardRecord] = []
    for record in records:
        text = str(record.get("text", ""))
        tags = tuple(str(tag) for tag in record.get("niche_tags", [])) or infer_niche_tags(text)
        cards.append(
            CardRecord(
                card_id=str(record["card_id"]),
                source=str(record["source"]),
                external_id=str(record["external_id"]),
                title=str(record.get("title", "")),
                summary=str(record.get("summary", "")),
                url=str(record["url"]),
                text=text,
                published_at=_parse_datetime(record.get("published_at")),
                niche_tags=tags,
            )
        )
    return cards


def build_report(
    records: list[dict[str, Any]],
    *,
    start_month: date,
    months: int,
    niches: tuple[str, ...],
    snapshot: str | None = None,
    snapshot_sha256: str | None = None,
) -> dict[str, Any]:
    if not niches:
        raise ValueError("at least one niche is required")
    cards = records_to_cards(records)
    summaries = TrendAnalyzer().analyze(
        cards,
        niches=list(niches),
        start_month=start_month,
        months=months,
    )
    tags = Counter(tag for card in cards for tag in card.niche_tags)
    dated_card_count = sum(isinstance(card.published_at, datetime) for card in cards)
    return {
        "schema": "idea-validator.trend-report/v2",
        "snapshot": snapshot,
        "snapshot_sha256": snapshot_sha256,
        "card_count": len(cards),
        "dated_card_count": dated_card_count,
        "tagged_card_count": sum(bool(card.niche_tags) for card in cards),
        "quality": {
            "all_cards_tagged": all(bool(card.niche_tags) for card in cards),
            "publication_date_coverage": dated_card_count / len(cards) if cards else 0.0,
            "requested_niches_nonempty": bool(niches),
        },
        "source_counts": dict(sorted(Counter(card.source for card in cards).items())),
        "niche_counts": dict(sorted(tags.items())),
        "start_month": start_month.isoformat()[:7],
        "months": months,
        "niches": list(niches),
        "trends": [
            {
                "niche": summary.niche,
                "monthly_counts": summary.monthly_counts,
                "classification": summary.classification,
                "gap": summary.gap,
            }
            for summary in summaries
        ],
    }


def _parse_datetime(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    return datetime.fromisoformat(value)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, nargs="?", default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--start-month", default="2026-01")
    parser.add_argument("--months", type=int, default=12)
    parser.add_argument("--niche", action="append", dest="niches")
    args = parser.parse_args()
    start_month = date.fromisoformat(f"{args.start_month}-01")
    niches = tuple(args.niches or DEFAULT_NICHES)
    report = build_report(
        load_records(args.input),
        start_month=start_month,
        months=args.months,
        niches=niches,
        snapshot=str(args.input),
        snapshot_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
