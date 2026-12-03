"""Audit a JSONL corpus for provenance, uniqueness, and source coverage."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from services.collection.src.ingestion import canonicalize_url, stable_id
from services.collection.src.policy import INJECTION_MARKERS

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


def _parse_timestamp(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)


def _publication_after_fetch(record: dict[str, Any]) -> bool:
    published_at = _parse_timestamp(record.get("published_at"))
    fetched_at = _parse_timestamp(record.get("fetched_at"))
    return published_at is not None and fetched_at is not None and published_at > fetched_at


def audit_manifest(
    snapshot: Path, manifest_path: Path, records: list[dict[str, Any]]
) -> dict[str, Any]:
    """Verify the manifest binds to the exact snapshot and its record inventory."""

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"passed": False, "error": type(exc).__name__, "path": str(manifest_path)}
    if not isinstance(manifest, dict):
        return {"passed": False, "error": "manifest_not_object", "path": str(manifest_path)}
    source_counts = dict(
        sorted(Counter(str(record.get("source", "")) for record in records).items())
    )
    checks = {
        "schema": manifest.get("schema") == "idea-validator.corpus-manifest/v1",
        "snapshot_sha256": manifest.get("snapshot_sha256")
        == hashlib.sha256(snapshot.read_bytes()).hexdigest(),
        "record_count": manifest.get("record_count") == len(records),
        "source_counts": manifest.get("source_counts") == source_counts,
        "secret_free": manifest.get("secret_free") is True,
    }
    return {
        "passed": all(checks.values()),
        "checks": checks,
        "path": str(manifest_path),
        "snapshot_sha256": hashlib.sha256(snapshot.read_bytes()).hexdigest(),
    }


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
            for field in ("source", "external_id", "url", "published_at", "fetched_at")
        )
    ]
    invalid_published_dates = [
        index
        for index, record in enumerate(records, start=1)
        if _parse_timestamp(record.get("published_at")) is None
    ]
    invalid_fetched_dates = [
        index
        for index, record in enumerate(records, start=1)
        if _parse_timestamp(record.get("fetched_at")) is None
    ]
    publication_after_fetch = [
        index
        for index, record in enumerate(records, start=1)
        if _publication_after_fetch(record)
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
    unsafe_instruction_lines = [
        index
        for index, record in enumerate(records, start=1)
        if any(marker in str(record.get("text", "")).casefold() for marker in INJECTION_MARKERS)
    ]
    sensitive_field_names = [
        index
        for index, record in enumerate(records, start=1)
        if any(
            any(
                term in str(field).casefold()
                for term in ("password", "token", "secret", "api_key")
            )
            for field in record
        )
    ]
    checks = {
        "minimum_card_count": len(records) >= minimum_cards,
        "minimum_source_count": len({source for source in sources if source}) >= minimum_sources,
        "unique_canonical_urls": not duplicate_urls,
        "unique_card_ids": not duplicate_ids,
        "provenance_complete": not missing_provenance,
        "publication_dates_valid": not invalid_published_dates,
        "fetch_dates_valid": not invalid_fetched_dates,
        "publication_not_after_fetch": not publication_after_fetch,
        "non_empty_text": not empty_text,
        "sanitized_text": not unsafe_instruction_lines,
        "secret_free_fields": not sensitive_field_names,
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
        "invalid_published_date_lines": invalid_published_dates,
        "invalid_fetched_date_lines": invalid_fetched_dates,
        "publication_after_fetch_lines": publication_after_fetch,
        "empty_text_lines": empty_text,
        "unsafe_instruction_lines": unsafe_instruction_lines,
        "sensitive_field_lines": sensitive_field_names,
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
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    report = audit_records(
        read_records(args.input),
        minimum_cards=args.minimum_cards,
        minimum_sources=args.minimum_sources,
    )
    if args.manifest:
        manifest_report = audit_manifest(args.input, args.manifest, read_records(args.input))
        report["manifest"] = manifest_report
        report["checks"]["reproducible_manifest"] = manifest_report["passed"]
        report["passed"] = all(report["checks"].values())
    serialized = json.dumps(report, indent=2, sort_keys=True)
    print(serialized)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(serialized + "\n", encoding="utf-8")
    return 0 if report["passed"] or args.allow_partial else 2


if __name__ == "__main__":
    raise SystemExit(main())
