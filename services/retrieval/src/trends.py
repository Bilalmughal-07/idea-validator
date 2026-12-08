"""M7 deterministic niche time-series and opportunity-gap analysis."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime

from services.collection.src.ingestion import CardRecord
from services.collection.src.tagging import infer_niche_tags

TrendClass = str


@dataclass(frozen=True)
class TrendSummary:
    niche: str
    monthly_counts: dict[str, int]
    classification: TrendClass
    gap: bool


class TrendAnalyzer:
    def __init__(self, *, saturation_count: int = 8) -> None:
        self.saturation_count = saturation_count

    def coverage_gaps(self, cards: list[CardRecord], query: str) -> list[str]:
        """Find niches missing from the six months up to the newest dated card."""
        dated = [card.published_at.date() for card in cards if card.published_at]
        if not dated:
            return []
        trends = self.analyze(
            cards, niches=[tag for tag in infer_niche_tags(query) if tag != "general"],
            start_month=_add_months(max(dated), -5),
        )
        return [summary.niche for summary in trends if summary.gap]

    def analyze(
        self,
        cards: list[CardRecord],
        *,
        niches: list[str],
        start_month: date,
        months: int = 6,
    ) -> list[TrendSummary]:
        if months < 1:
            raise ValueError("months must be positive")
        month_keys = [_add_months(start_month, offset).isoformat()[:7] for offset in range(months)]
        counts: dict[str, Counter[str]] = {niche: Counter() for niche in niches}
        for card in cards:
            if not isinstance(card.published_at, datetime):
                continue
            key = card.published_at.date().isoformat()[:7]
            for niche in set(card.niche_tags).intersection(niches):
                if key in month_keys:
                    counts[niche][key] += 1
        return [
            TrendSummary(
                niche=niche,
                monthly_counts={month: counts[niche][month] for month in month_keys},
                classification=_classify(
                    [counts[niche][month] for month in month_keys], self.saturation_count
                ),
                gap=sum(counts[niche].values()) == 0,
            )
            for niche in niches
        ]


def _classify(values: list[int], saturation_count: int) -> TrendClass:
    if not values or sum(values) == 0:
        return "gap"
    if sum(values) >= saturation_count:
        return "saturated"
    if len(values) > 1 and values[-1] > values[0]:
        return "rising"
    return "flat"


def _add_months(value: date, offset: int) -> date:
    month_index = value.year * 12 + value.month - 1 + offset
    year, month_zero = divmod(month_index, 12)
    return date(year, month_zero + 1, 1)
