from __future__ import annotations

from services.agents.src.debate import CandidateIdea, EvidenceDebate


def test_debate_is_bounded_and_accepts_evidence_backed_candidate() -> None:
    candidate = CandidateIdea(
        idea_id="idea-1",
        statement="Students report a weekly planning problem",
        evidence_ids=("e1", "e2", "e3"),
    )
    evidence = {
        "e1": "Students report a weekly planning problem.",
        "e2": "Students report a weekly planning problem in interviews.",
        "e3": "Students report a weekly planning problem in surveys.",
    }

    result = EvidenceDebate(max_rounds=3).run(candidate, evidence)

    assert result.status == "ACCEPTED"
    assert result.rounds <= 3
    assert [turn.role for turn in result.turns] == ["ideator", "gap_analyst", "skeptic"]
    assert all(turn.evidence_ids for turn in result.turns)


def test_debate_abstains_when_independent_evidence_is_insufficient() -> None:
    candidate = CandidateIdea(
        idea_id="idea-2", statement="Students report a planning problem", evidence_ids=("e1",)
    )

    result = EvidenceDebate(max_rounds=3).run(
        candidate, {"e1": "Students report a planning problem"}
    )

    assert result.status == "INSUFFICIENT_EVIDENCE"
    assert result.rounds == 2
    assert result.turns[-1].role == "gap_analyst"
