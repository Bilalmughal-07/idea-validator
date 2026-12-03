"""M8 deterministic ideator, gap analyst, and skeptic loop."""

from __future__ import annotations

from dataclasses import dataclass

from services.guardrails.src.rails import ClaimChecker


@dataclass(frozen=True)
class CandidateIdea:
    idea_id: str
    statement: str
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True)
class DebateTurn:
    role: str
    message: str
    evidence_ids: tuple[str, ...]
    accepted: bool


@dataclass(frozen=True)
class DebateResult:
    status: str
    rounds: int
    turns: tuple[DebateTurn, ...]
    reason: str


class EvidenceDebate:
    def __init__(self, *, max_rounds: int = 3, checker: ClaimChecker | None = None) -> None:
        if max_rounds < 1:
            raise ValueError("max_rounds must be positive")
        self.max_rounds = max_rounds
        self.checker = checker or ClaimChecker()

    def run(self, candidate: CandidateIdea, evidence: dict[str, str]) -> DebateResult:
        turns: list[DebateTurn] = []
        cited = tuple(item for item in candidate.evidence_ids if item in evidence)
        turns.append(
            DebateTurn(
                role="ideator",
                message=candidate.statement,
                evidence_ids=candidate.evidence_ids,
                accepted=bool(cited),
            )
        )
        if len(cited) < 3:
            turns.append(
                DebateTurn(
                    role="gap_analyst",
                    message=(
                        "Insufficient independent evidence; collect more sources before scoring."
                    ),
                    evidence_ids=cited,
                    accepted=False,
                )
            )
            return DebateResult(
                status="INSUFFICIENT_EVIDENCE",
                rounds=min(2, self.max_rounds),
                turns=tuple(turns),
                reason="at least three cited evidence items are required",
            )

        check = self.checker.check(
            candidate.statement, evidence, evidence_ids=candidate.evidence_ids
        )
        turns.append(
            DebateTurn(
                role="gap_analyst",
                message="Evidence coverage checked.",
                evidence_ids=candidate.evidence_ids,
                accepted=check.supported,
            )
        )
        turns.append(
            DebateTurn(
                role="skeptic",
                message=check.reason,
                evidence_ids=candidate.evidence_ids,
                accepted=check.supported,
            )
        )
        return DebateResult(
            status="ACCEPTED" if check.supported else "INSUFFICIENT_EVIDENCE",
            rounds=min(3, self.max_rounds),
            turns=tuple(turns),
            reason=check.reason,
        )
