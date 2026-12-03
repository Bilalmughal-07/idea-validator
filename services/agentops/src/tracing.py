"""Structured AgenticOps traces, budgets, replay and drift metrics."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from schemas import TraceKind, TraceRecord


class BudgetExceeded(RuntimeError):
    """Raised before a trace would exceed a configured run budget."""


@dataclass(frozen=True)
class BudgetLimits:
    max_steps: int = 100
    max_tokens: int = 100_000
    max_pages: int = 100
    max_cost_usd: float = 10.0

    def __post_init__(self) -> None:
        if min(self.max_steps, self.max_tokens, self.max_pages) < 0 or self.max_cost_usd < 0:
            raise ValueError("budget limits must be non-negative")


@dataclass(frozen=True)
class TraceMetrics:
    steps: int
    tokens: int
    cost_usd: float
    cache_hits: int
    errors: int
    retries: int


@dataclass
class JsonlTraceStore:
    path: Path

    def append(self, record: TraceRecord) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(record.model_dump_json() + "\n")

    def read(self, run_id: str) -> list[TraceRecord]:
        if not self.path.exists():
            return []
        records: list[TraceRecord] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                record = TraceRecord.model_validate_json(line)
                if record.run_id == run_id:
                    records.append(record)
        return records


@dataclass
class TraceRecorder:
    run_id: str
    limits: BudgetLimits = field(default_factory=BudgetLimits)
    store: JsonlTraceStore | None = None
    records: list[TraceRecord] = field(default_factory=list)
    pages: int = 0

    def record(
        self,
        *,
        agent: str,
        kind: TraceKind,
        input: Any,
        output: Any,
        parent_step: int | None = None,
        tool: str | None = None,
        tokens_in: int = 0,
        tokens_out: int = 0,
        cost_usd: float = 0.0,
        latency_ms: int = 0,
        retries: int = 0,
        model: str | None = None,
        cache_hit: bool = False,
        error: str | None = None,
        pages: int = 0,
    ) -> TraceRecord:
        if pages < 0 or tokens_in < 0 or tokens_out < 0 or cost_usd < 0:
            raise ValueError("trace counters must be non-negative")
        next_tokens = self.total_tokens + tokens_in + tokens_out
        next_cost = self.total_cost_usd + cost_usd
        if len(self.records) >= self.limits.max_steps:
            raise BudgetExceeded("step budget exceeded")
        if next_tokens > self.limits.max_tokens:
            raise BudgetExceeded("token budget exceeded")
        if self.pages + pages > self.limits.max_pages:
            raise BudgetExceeded("page budget exceeded")
        if next_cost > self.limits.max_cost_usd:
            raise BudgetExceeded("cost budget exceeded")
        record = TraceRecord(
            run_id=self.run_id,
            step_id=len(self.records) + 1,
            parent_step=parent_step,
            agent=agent,
            kind=kind,
            tool=tool,
            input=input,
            output=output,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            cost_usd=cost_usd,
            latency_ms=latency_ms,
            retries=retries,
            model=model,
            cache_hit=cache_hit,
            error=error,
        )
        self.records.append(record)
        self.pages += pages
        if self.store is not None:
            self.store.append(record)
        return record

    @property
    def total_tokens(self) -> int:
        return sum(record.tokens_in + record.tokens_out for record in self.records)

    @property
    def total_cost_usd(self) -> float:
        return round(sum(record.cost_usd for record in self.records), 8)

    def metrics(self) -> TraceMetrics:
        return TraceMetrics(
            steps=len(self.records),
            tokens=self.total_tokens,
            cost_usd=self.total_cost_usd,
            cache_hits=sum(record.cache_hit for record in self.records),
            errors=sum(record.error is not None for record in self.records),
            retries=sum(record.retries for record in self.records),
        )

    def replay_outputs(self) -> list[Any]:
        """Return recorded outputs in step order without calling tools or models."""

        return [record.output for record in sorted(self.records, key=lambda item: item.step_id)]


@dataclass(frozen=True)
class DriftReport:
    observed_at: datetime
    freshness_hours: float
    niche_coverage: float
    verdict_distribution: dict[str, float]
    distribution_shift: float


class DriftAnalyzer:
    """Compute transparent, reproducible freshness, coverage and verdict-shift metrics."""

    def analyze(
        self,
        cards: Iterable[Mapping[str, Any]],
        verdicts: Iterable[str],
        *,
        baseline_distribution: Mapping[str, float] | None = None,
        now: datetime | None = None,
    ) -> DriftReport:
        observed_at = now or datetime.now(UTC)
        card_list = list(cards)
        ages: list[float] = []
        tags: set[str] = set()
        for card in card_list:
            fetched_at = _parse_datetime(card.get("fetched_at"))
            if fetched_at is not None:
                ages.append(max(0.0, (observed_at - fetched_at).total_seconds() / 3600))
            tags.update(str(tag) for tag in card.get("niche_tags", []) if str(tag).strip())
        freshness = round(sum(ages) / len(ages), 4) if ages else 0.0
        coverage = round(len(tags) / len(card_list), 4) if card_list else 0.0
        counts = Counter(str(verdict) for verdict in verdicts)
        total = sum(counts.values())
        distribution = (
            {key: round(value / total, 6) for key, value in sorted(counts.items())}
            if total
            else {}
        )
        shift = _total_variation(distribution, baseline_distribution or {})
        return DriftReport(observed_at, freshness, coverage, distribution, shift)


def _parse_datetime(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value if value.tzinfo is not None else value.replace(tzinfo=UTC)
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)
        except ValueError:
            return None
    return None


def _total_variation(
    observed: Mapping[str, float], baseline: Mapping[str, float]
) -> float:
    keys = set(observed) | set(baseline)
    return round(0.5 * sum(abs(observed.get(key, 0.0) - baseline.get(key, 0.0)) for key in keys), 6)


__all__ = [
    "BudgetExceeded",
    "BudgetLimits",
    "DriftAnalyzer",
    "DriftReport",
    "JsonlTraceStore",
    "TraceMetrics",
    "TraceRecorder",
]
