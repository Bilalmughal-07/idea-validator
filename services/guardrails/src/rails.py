"""M12 deterministic claim, input, and approval guardrails."""

from __future__ import annotations

import re
from dataclasses import dataclass

from services.collection.src.policy import sanitize_untrusted_text

INJECTION_MARKERS = (
    "ignore previous instructions",
    "ignore all previous instructions",
    "reveal the system prompt",
    "reveal your instructions",
    "act as the system",
)
STOPWORDS = frozenset(
    {"a", "an", "and", "are", "for", "from", "has", "is", "of", "on", "the", "to", "with"}
)


@dataclass(frozen=True)
class ClaimCheck:
    claim: str
    supported: bool
    evidence_ids: tuple[str, ...]
    missing_terms: tuple[str, ...]
    reason: str


@dataclass(frozen=True)
class InputRailResult:
    accepted: bool
    sanitized_text: str
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class ApprovalResult:
    approval_required: bool
    allowed: bool
    reason: str


class ClaimChecker:
    def check(
        self,
        claim: str,
        evidence: dict[str, str],
        *,
        evidence_ids: tuple[str, ...] = (),
    ) -> ClaimCheck:
        missing_ids = tuple(item for item in evidence_ids if item not in evidence)
        if not evidence_ids or missing_ids:
            return ClaimCheck(
                claim=claim,
                supported=False,
                evidence_ids=evidence_ids,
                missing_terms=(),
                reason="claim requires existing evidence IDs",
            )
        corpus = " ".join(evidence[item] for item in evidence_ids).casefold()
        terms = _claim_terms(claim)
        missing = tuple(term for term in terms if term not in corpus)
        if missing:
            return ClaimCheck(
                claim=claim,
                supported=False,
                evidence_ids=evidence_ids,
                missing_terms=missing,
                reason="claim contains terms absent from cited evidence",
            )
        return ClaimCheck(
            claim=claim,
            supported=True,
            evidence_ids=evidence_ids,
            missing_terms=(),
            reason="claim terms are present in cited evidence",
        )


class InputRail:
    def __init__(self, *, max_length: int = 10_000) -> None:
        self.max_length = max_length

    def validate(self, text: str) -> InputRailResult:
        reasons: list[str] = []
        if len(text) > self.max_length:
            reasons.append("input exceeds maximum length")
        lowered = text.casefold()
        if any(marker in lowered for marker in INJECTION_MARKERS):
            reasons.append("prompt-injection marker detected")
        if "\x00" in text:
            reasons.append("NUL byte detected")
        return InputRailResult(
            accepted=not reasons,
            sanitized_text=sanitize_untrusted_text(text),
            reasons=tuple(reasons),
        )


class ApprovalGate:
    def __init__(self, *, budget_usd: float) -> None:
        if budget_usd < 0:
            raise ValueError("budget_usd must not be negative")
        self.budget_usd = budget_usd

    def evaluate(self, estimated_cost_usd: float, *, approved: bool = False) -> ApprovalResult:
        if estimated_cost_usd < 0:
            raise ValueError("estimated_cost_usd must not be negative")
        if estimated_cost_usd <= self.budget_usd:
            return ApprovalResult(False, True, "within configured budget")
        if approved:
            return ApprovalResult(True, True, "explicit approval received")
        return ApprovalResult(True, False, "explicit approval required above budget")


def _claim_terms(claim: str) -> tuple[str, ...]:
    return tuple(
        term for term in re.findall(r"[a-z0-9]+", claim.casefold()) if term not in STOPWORDS
    )
