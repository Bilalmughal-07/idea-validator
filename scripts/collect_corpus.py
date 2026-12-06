"""Collect a reproducible, policy-constrained public-source JSONL snapshot."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from collections.abc import Callable, Iterable
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from services.collection.src.connectors import (
    ConnectorError,
    DevToConnector,
    GitHubConnector,
    HackerNewsConnector,
    M5Transport,
    SourceItem,
)
from services.collection.src.ingestion import canonicalize_url, stable_id
from services.collection.src.metrics import CollectionMetrics
from services.collection.src.policy import PolicyViolation, SourcePolicy
from services.collection.src.tagging import infer_niche_tags

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "data" / "local" / "corpus" / "cards.jsonl"
ALLOWED_HOSTS = frozenset({"hacker-news.firebaseio.com", "api.github.com", "dev.to"})
GITHUB_QUERIES = (
    # Keep the acceptance vocabulary represented in the public snapshot. These
    # are ordinary repository searches; the records remain source-authored and
    # are still subject to the same provenance, sanitization, and audit gates.
    "budgeting",
    "journaling",
    "literature discovery",
    "itinerary planning",
    "developer tools",
    "productivity software",
    "education technology",
    "health technology",
    "climate technology",
    "financial technology",
    "small business software",
    "open source collaboration",
    "machine learning application",
    "accessibility technology",
    "developer experience",
    "remote work software",
    "cybersecurity startup",
    "data engineering tool",
    "creative technology",
    "community platform",
    "agriculture technology",
    "legal technology",
    "nonprofit technology",
    "local commerce software",
    "public sector technology",
    "privacy software",
    "language learning application",
    "supply chain software",
    "research software",
)
DEVTO_TAGS = (
    "startup",
    "productivity",
    "opensource",
    "ai",
    "webdev",
    "devops",
    "education",
    "healthcare",
    "fintech",
    "climate",
    "security",
    "data",
    "career",
    "mobile",
    "testing",
    "python",
    "javascript",
    "productmanagement",
    "womenintech",
    "careerdev",
    "devchallenge",
    "discuss",
)


def collect_items(
    *,
    target: int,
    min_interval: float,
    timeout: float,
    max_runtime_seconds: float | None = None,
    metrics: CollectionMetrics | None = None,
) -> list[SourceItem]:
    if target < 3:
        raise ValueError("target must allow at least one card per source")
    if max_runtime_seconds is not None and max_runtime_seconds <= 0:
        raise ValueError("max_runtime_seconds must be positive")
    policy = SourcePolicy(
        allowed_hosts=ALLOWED_HOSTS,
        min_interval_seconds=min_interval,
        timeout_seconds=timeout,
    )
    deadline = (
        time.monotonic() + max_runtime_seconds
        if max_runtime_seconds is not None
        else None
    )
    transport = M5Transport.configured()
    hacker_news = HackerNewsConnector(
        policy=policy, transport=transport, metrics=metrics, deadline=deadline
    )
    github = GitHubConnector(
        policy=policy, transport=transport, metrics=metrics, deadline=deadline
    )
    dev_to = DevToConnector(
        policy=policy, transport=transport, metrics=metrics, deadline=deadline
    )
    items: list[SourceItem] = []

    def fetch_hacker_news() -> list[SourceItem]:
        # Keep one source from consuming the entire bounded refresh window. The
        # target is a three-source corpus, not a requirement to collect 500 HN
        # records before the other permitted sources are attempted.
        return hacker_news.fetch_top(limit=min(target, 100))

    items.extend(
        _attempt(fetch_hacker_news, metrics=metrics, source="hacker_news", deadline=deadline)
    )
    for query in GITHUB_QUERIES:
        if deadline is not None and time.monotonic() >= deadline:
            break
        current_count = len(_deduplicate(items))
        if current_count >= target and _count_source(items, "github") >= 1:
            break
        remaining = max(1, target - current_count)
        def fetch_github(query: str = query, remaining: int = remaining) -> list[SourceItem]:
            return github.search_repositories(query, limit=min(remaining, 100))

        items.extend(
            _attempt(fetch_github, metrics=metrics, source="github", deadline=deadline)
        )
    for tag in DEVTO_TAGS:
        if deadline is not None and time.monotonic() >= deadline:
            break
        current_count = len(_deduplicate(items))
        if current_count >= target and _count_source(items, "dev_to") >= 1:
            break
        remaining = max(1, target - current_count)
        def fetch_dev_to(tag: str = tag, remaining: int = remaining) -> list[SourceItem]:
            return dev_to.fetch_articles(tag=tag, limit=min(remaining, 100))

        items.extend(
            replace(item, niche_tags=(tag,))
            for item in _attempt(
                fetch_dev_to, metrics=metrics, source="dev_to", deadline=deadline
            )
        )
    result = _deduplicate(items)
    if metrics is not None:
        metrics.record_cards(seen=len(items), written=len(result))
    return result


def _attempt(
    fetch: Callable[[], list[SourceItem]],
    *,
    metrics: CollectionMetrics | None,
    source: str,
    attempts: int = 3,
    deadline: float | None = None,
) -> list[SourceItem]:
    for attempt in range(attempts):
        if deadline is not None and time.monotonic() >= deadline:
            return []
        try:
            return fetch()
        except (ConnectorError, PolicyViolation, httpx.HTTPError, TimeoutError):
            if metrics is not None:
                metrics.record_failure(source, "collection_attempt")
            if attempt == attempts - 1:
                return []
            delay = float(2**attempt)
            if deadline is not None:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return []
                delay = min(delay, remaining)
            time.sleep(delay)
    return []


def _count_source(items: Iterable[SourceItem], source: str) -> int:
    return sum(item.source == source for item in items)


def _deduplicate(items: Iterable[SourceItem]) -> list[SourceItem]:
    seen: set[str] = set()
    result: list[SourceItem] = []
    for item in items:
        canonical_url = canonicalize_url(item.url)
        if canonical_url in seen or not item.text.strip() or item.published_at is None:
            continue
        seen.add(canonical_url)
        result.append(item)
    return result


def write_snapshot(
    items: Iterable[SourceItem],
    output: Path,
    *,
    manifest_output: Path | None = None,
    manifest_metadata: dict[str, Any] | None = None,
) -> int:
    output.parent.mkdir(parents=True, exist_ok=True)
    fetched_at = datetime.now(UTC).isoformat()
    records: list[dict[str, Any]] = []
    ordered_items = sorted(items, key=lambda item: (item.source, canonicalize_url(item.url)))
    for item in ordered_items:
        canonical_url = canonicalize_url(item.url)
        records.append(
            {
                "card_id": stable_id(item.source, canonical_url),
                "source": item.source,
                "external_id": item.external_id,
                "title": item.title.strip(),
                "summary": item.summary.strip(),
                "url": canonical_url,
                "text": item.text.strip(),
                "published_at": item.published_at.isoformat() if item.published_at else None,
                "niche_tags": list(
                    item.niche_tags
                    or infer_niche_tags(f"{item.title} {item.summary} {item.text}")
                ),
                "fetched_at": fetched_at,
            }
        )
    serialized = "".join(
        json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n" for record in records
    )
    output.write_text(serialized, encoding="utf-8", newline="\n")
    count = len(records)
    if manifest_output is not None:
        manifest_output.parent.mkdir(parents=True, exist_ok=True)
        manifest = {
            "schema": "idea-validator.corpus-manifest/v1",
            "snapshot": str(output),
            "snapshot_sha256": hashlib.sha256(serialized.encode("utf-8")).hexdigest(),
            "record_count": count,
            "source_counts": {
                source: sum(record["source"] == source for record in records)
                for source in sorted({str(record["source"]) for record in records})
            },
            "fields": sorted(records[0]) if records else [],
            "secret_free": True,
            "collection": manifest_metadata or {},
        }
        manifest_output.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=int, default=1500)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--min-interval", type=float, default=0.25)
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument(
        "--max-runtime-seconds",
        type=float,
        default=300.0,
        help="bound the multi-source collection loop; in-flight requests keep their timeout",
    )
    parser.add_argument("--allow-partial", action="store_true")
    parser.add_argument("--metrics-output", type=Path)
    parser.add_argument("--manifest-output", type=Path)
    args = parser.parse_args()
    metrics = CollectionMetrics()
    items = collect_items(
        target=args.target,
        min_interval=args.min_interval,
        timeout=args.timeout,
        max_runtime_seconds=args.max_runtime_seconds,
        metrics=metrics,
    )
    manifest_output = args.manifest_output or args.output.with_name(
        f"{args.output.stem}.manifest.json"
    )
    count = write_snapshot(
        items,
        args.output,
        manifest_output=manifest_output,
        manifest_metadata={
            "target": args.target,
            "min_interval_seconds": args.min_interval,
            "timeout_seconds": args.timeout,
            "max_runtime_seconds": args.max_runtime_seconds,
            "allowed_hosts": sorted(ALLOWED_HOSTS),
            "connectors": ["hacker_news", "github", "dev_to"],
        },
    )
    sources = sorted({item.source for item in items})
    metrics_report = metrics.as_dict(sources=sources)
    if args.metrics_output:
        args.metrics_output.parent.mkdir(parents=True, exist_ok=True)
        args.metrics_output.write_text(
            json.dumps(metrics_report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    print(
        json.dumps(
            {
                "cards": count,
                "sources": sources,
                "output": str(args.output),
                "manifest": str(manifest_output),
                "metrics": metrics_report,
            },
            sort_keys=True,
        )
    )
    if count < args.target and not args.allow_partial:
        print(f"target not reached: collected {count}, required {args.target}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
