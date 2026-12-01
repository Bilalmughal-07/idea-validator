"""Build a retrieval index manifest from a collected JSONL snapshot."""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from services.collection.src.connectors import SourceItem
from services.collection.src.ingestion import CardIngestionService
from services.retrieval.src.hybrid import HybridRetriever

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "local" / "corpus" / "cards.jsonl"
DEFAULT_OUTPUT = ROOT / "data" / "local" / "corpus" / "index-manifest.json"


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


def build_manifest(records: list[dict[str, Any]], *, snapshot: str) -> dict[str, Any]:
    service = CardIngestionService(chunk_size=800)
    items = [
        SourceItem(
            source=str(record["source"]),
            external_id=str(record["external_id"]),
            title=str(record["title"]),
            summary=str(record.get("summary", "")),
            url=str(record["url"]),
            text=str(record["text"]),
            published_at=_parse_datetime(record.get("published_at")),
            niche_tags=tuple(str(tag) for tag in record.get("niche_tags", [])),
        )
        for record in records
    ]
    ingestion = service.ingest(items)
    retriever = HybridRetriever(service.store)
    stats = retriever.index_stats
    return {
        "snapshot": snapshot,
        "cards_in_snapshot": len(records),
        "ingestion": {
            "new_cards": ingestion.new_cards,
            "duplicate_cards": ingestion.duplicate_cards,
            "new_chunks": ingestion.new_chunks,
            "total_cards": ingestion.total_cards,
        },
        "index": {
            "card_count": stats.card_count,
            "chunk_count": stats.chunk_count,
            "keyword_count": stats.keyword_count,
            "vector_count": stats.vector_count,
            "vector_dimension": stats.vector_dimension,
        },
        "citation_fields": ["evidence_id", "source", "url", "published_at"],
    }


def _parse_datetime(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    return datetime.fromisoformat(value)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, nargs="?", default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    manifest = build_manifest(load_records(args.input), snapshot=str(args.input))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(manifest, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
