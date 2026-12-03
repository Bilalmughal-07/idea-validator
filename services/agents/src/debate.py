"""M8 deterministic ideator, gap analyst, and skeptic loop."""

from __future__ import annotations

from dataclasses import dataclass

from services.guardrails.src.rails import ClaimChecker, InputRail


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
    def __init__(
        self,
        *,
        max_rounds: int = 3,
        checker: ClaimChecker | None = None,
        input_rail: InputRail | None = None,
    ) -> None:
        if max_rounds < 1:
            raise ValueError("max_rounds must be positive")
        self.max_rounds = max_rounds
        self.checker = checker or ClaimChecker()
        self.input_rail = input_rail or InputRail(max_length=2_000)

    def run(self, candidate: CandidateIdea, evidence: dict[str, str]) -> DebateResult:
        turns: list[DebateTurn] = []
        cited = tuple(dict.fromkeys(item for item in candidate.evidence_ids if item in evidence))
        input_result = self.input_rail.validate(candidate.statement)
        turns.append(
            DebateTurn(
                role="ideator",
                message=candidate.statement,
                evidence_ids=cited,
                accepted=bool(cited) and input_result.accepted,
            )
        )
        if not input_result.accepted:
            turns.append(
                DebateTurn(
                    role="gap_analyst",
                    message="Input rejected by the security rail.",
                    evidence_ids=cited,
                    accepted=False,
                )
            )
            return DebateResult(
                status="INSUFFICIENT_EVIDENCE",
                rounds=min(2, self.max_rounds),
                turns=tuple(turns),
                reason="candidate statement failed input security validation",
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
