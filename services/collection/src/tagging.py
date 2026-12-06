"""Explainable, deterministic niche tagging for source text."""

from __future__ import annotations

import re

NicheRules = tuple[tuple[str, tuple[str, ...]], ...]
NICHE_RULES: NicheRules = (
    ("education", ("education", "student", "learning", "school", "course")),
    ("health", ("health", "medical", "clinic", "patient", "wellness")),
    ("climate", ("climate", "carbon", "energy", "sustainability", "emission")),
    ("fintech", ("finance", "fintech", "payment", "banking", "budget")),
    ("productivity", ("productivity", "workflow", "task", "calendar", "planning")),
    ("security", ("security", "privacy", "identity", "authentication", "vulnerability")),
    ("data", ("data", "analytics", "database", "pipeline", "visualization")),
    ("developer_tools", ("developer", "software", "api", "testing", "devops")),
    ("accessibility", ("accessibility", "screen reader", "inclusive", "disability")),
    ("commerce", ("commerce", "retail", "shopping", "marketplace", "ecommerce")),
)


def infer_niche_tags(text: str, *, max_tags: int = 3) -> tuple[str, ...]:
    """Return bounded tags from explicit keyword rules; no model or external state is used."""

    if max_tags < 1:
        raise ValueError("max_tags must be positive")
    normalized = " ".join(re.findall(r"[a-z0-9]+", text.casefold()))
    matches = [niche for niche, terms in NICHE_RULES if any(term in normalized for term in terms)]
    return tuple(matches[:max_tags] or ("general",))
