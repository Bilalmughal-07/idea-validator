"""Audit a JSONL corpus for provenance, uniqueness, and source coverage."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from services.collection.src.ingestion import canonicalize_url, stable_id

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "local" / "corpus" / "cards.jsonl"


def read_records(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid JSON at line {line_number}") from exc
            if not isinstance(value, dict):
                raise ValueError(f"record at line {line_number} is not an object")
            records.append(value)
    return records


def audit_records(
    records: list[dict[str, Any]], *, minimum_cards: int = 1500, minimum_sources: int = 3
) -> dict[str, Any]:
    sources = Counter(str(record.get("source", "")) for record in records)
    urls = [canonicalize_url(str(record.get("url", ""))) for record in records if record.get("url")]
    card_ids = [str(record.get("card_id", "")) for record in records]
    missing_provenance = [
        index
        for index, record in enumerate(records, start=1)
        if any(
            not str(record.get(field, "")).strip()
            for field in ("source", "external_id", "url", "fetched_at")
        )
    ]
    empty_text = [
        index
        for index, record in enumerate(records, start=1)
        if not str(record.get("text", "")).strip()
    ]
    wrong_ids = [
        index
        for index, record in enumerate(records, start=1)
        if record.get("url")
        and record.get("source")
        and record.get("card_id")
        != stable_id(str(record["source"]), canonicalize_url(str(record["url"])))
    ]
    duplicate_urls = sorted(url for url, count in Counter(urls).items() if url and count > 1)
    duplicate_ids = sorted(
        card_id for card_id, count in Counter(card_ids).items() if card_id and count > 1
    )
    checks = {
        "minimum_card_count": len(records) >= minimum_cards,
        "minimum_source_count": len({source for source in sources if source}) >= minimum_sources,
        "unique_canonical_urls": not duplicate_urls,
        "unique_card_ids": not duplicate_ids,
        "provenance_complete": not missing_provenance,
        "non_empty_text": not empty_text,
        "stable_ids": not wrong_ids,
    }
    return {
        "passed": all(checks.values()),
        "checks": checks,
        "card_count": len(records),
        "source_count": len({source for source in sources if source}),
        "source_counts": dict(sorted(sources.items())),
        "duplicate_urls": duplicate_urls,
        "duplicate_card_ids": duplicate_ids,
        "missing_provenance_lines": missing_provenance,
        "empty_text_lines": empty_text,
        "wrong_stable_id_lines": wrong_ids,
        "minimum_cards": minimum_cards,
        "minimum_sources": minimum_sources,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, nargs="?", default=DEFAULT_INPUT)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--minimum-cards", type=int, default=1500)
    parser.add_argument("--minimum-sources", type=int, default=3)
    parser.add_argument("--allow-partial", action="store_true")
    args = parser.parse_args()
    report = audit_records(
        read_records(args.input),
        minimum_cards=args.minimum_cards,
        minimum_sources=args.minimum_sources,
    )
    serialized = json.dumps(report, indent=2, sort_keys=True)
    print(serialized)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(serialized + "\n", encoding="utf-8")
    return 0 if report["passed"] or args.allow_partial else 2


if __name__ == "__main__":
    raise SystemExit(main())
