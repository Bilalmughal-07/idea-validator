"""Deterministic M11 verdict engine.

The engine contains no LLM, network or persistence dependency. Models can supply dimension scores,
but only this code maps versioned inputs to the final verdict.
"""

from __future__ import annotations

from dataclasses import dataclass

from schemas import (
    ChallengeAdjustment,
    DimensionName,
    DimensionScore,
    GateResult,
    Verdict,
    VerdictGates,
    VerdictLabel,
    VerdictRequest,
    VerdictWeights,
    WhatWouldMakeGo,
)
from schemas.models import SensitivityReport

FIRST_FIVE = (
    DimensionName.DEMAND_PAIN,
    DimensionName.COMPETITION,
    DimensionName.DIFFERENTIATION,
    DimensionName.FEASIBILITY,
    DimensionName.RISK,
)


@dataclass(frozen=True)
class AdjustedScores:
    scores: tuple[DimensionScore, ...]
    reductions: dict[DimensionName, tuple[float, float]]


@dataclass(frozen=True)
class Decision:
    verdict: VerdictLabel
    score: float
    confidence: float
    weakest: DimensionName | None


class VerdictEngine:
    """Pure deterministic decision engine for M11."""

    def evaluate(self, request: VerdictRequest) -> Verdict:
        adjusted = self._apply_challenges(request.scores, request.accepted_challenges)
        gates = self._gates(request, adjusted.scores)
        decision = self._decide(request, adjusted.scores, gates)
        sensitivity = self._sensitivity(request, adjusted.scores, gates, decision.verdict)
        stability = "BORDERLINE" if sensitivity.flipped else "STABLE"
        what_would_make_go = self._what_would_make_go(request, adjusted.scores, gates, decision)
        return Verdict(
            idea_id=request.idea_id,
            version=request.version,
            run_id=request.run_id,
            verdict=decision.verdict,
            stability=stability,
            score=round(decision.score, 4),
            confidence=round(decision.confidence, 4),
            gates=gates,
            gate_explanations=self._gate_explanations(request, adjusted.scores, gates),
            weights=request.weights,
            thresholds=request.thresholds,
            scores=list(adjusted.scores),
            weakest_dimension=decision.weakest,
            what_would_make_go=what_would_make_go,
            sensitivity=sensitivity,
            versions={"engine": request.engine_version},
        )

    @staticmethod
    def _apply_challenges(
        scores: list[DimensionScore], challenges: list[ChallengeAdjustment]
    ) -> AdjustedScores:
        reductions: dict[DimensionName, tuple[float, float]] = {}
        for challenge in challenges:
            old_score, old_conf = reductions.get(challenge.dimension, (0.0, 0.0))
            reductions[challenge.dimension] = (
                min(1.0, old_score + challenge.score_reduction),
                old_conf + challenge.confidence_reduction,
            )
        adjusted: list[DimensionScore] = []
        for score in scores:
            score_reduction, confidence_reduction = reductions.get(score.dimension, (0.0, 0.0))
            adjusted.append(
                score.model_copy(
                    update={
                        "score": max(0.0, score.score - score_reduction),
                        "confidence": max(0.0, score.confidence - confidence_reduction),
                    }
                )
            )
        return AdjustedScores(tuple(adjusted), reductions)

    @staticmethod
    def _gates(request: VerdictRequest, scores: tuple[DimensionScore, ...]) -> VerdictGates:
        evidence = (
            GateResult.PASS
            if request.evidence_sources >= request.thresholds.min_evidence_sources
            and request.evidence_platforms >= request.thresholds.min_evidence_platforms
            else GateResult.FAIL
        )
        available_hours = (
            request.profile.hours_per_week
            * request.profile.weeks_available
            * request.profile.team_size
        )
        feasibility = (
            GateResult.PASS if request.estimated_build_hours <= available_hours else GateResult.FAIL
        )
        risk = GateResult.FAIL if request.risk_blocker else GateResult.PASS
        differentiation = next(
            score.score for score in scores if score.dimension == DimensionName.DIFFERENTIATION
        )
        duplicate = (
            GateResult.FAIL
            if request.same_user_duplicate
            and differentiation < request.thresholds.duplicate_min_differentiation
            else GateResult.PASS
        )
        return VerdictGates(
            evidence=evidence,
            feasibility=feasibility,
            risk=risk,
            duplicate=duplicate,
        )

    @staticmethod
    def _weighted_score(scores: tuple[DimensionScore, ...], weights: VerdictWeights) -> float:
        values = {score.dimension: score.score for score in scores}
        weighted = (
            weights.demand_pain * values[DimensionName.DEMAND_PAIN]
            + weights.competition * values[DimensionName.COMPETITION]
            + weights.differentiation * values[DimensionName.DIFFERENTIATION]
            + weights.feasibility * values[DimensionName.FEASIBILITY]
            + weights.risk * values[DimensionName.RISK]
            + weights.learning * values[DimensionName.LEARNING]
        )
        return weighted / 5

    @staticmethod
    def _gate_explanations(
        request: VerdictRequest, scores: tuple[DimensionScore, ...], gates: VerdictGates
    ) -> dict[str, str]:
        available_hours = (
            request.profile.hours_per_week
            * request.profile.weeks_available
            * request.profile.team_size
        )
        differentiation = next(
            score.score for score in scores if score.dimension == DimensionName.DIFFERENTIATION
        )
        return {
            "evidence": (
                f"{request.evidence_sources} independent sources across "
                f"{request.evidence_platforms} platforms"
            ),
            "feasibility": (
                f"estimated {request.estimated_build_hours:g} hours; "
                f"available {available_hours:g} hours"
            ),
            "risk": request.risk_blocker or "No legal or safety blocker reported",
            "duplicate": (request.duplicate_product or "No same-user duplicate identified")
            + f"; differentiation={differentiation:g}",
        }

    @staticmethod
    def _confidence(scores: tuple[DimensionScore, ...], evidence_sources: int) -> float:
        mean_confidence = sum(score.confidence for score in scores) / len(scores)
        return 0.7 * mean_confidence + 0.3 * min(1.0, evidence_sources / 5)

    def _decide(
        self,
        request: VerdictRequest,
        scores: tuple[DimensionScore, ...],
        gates: VerdictGates,
    ) -> Decision:
        weighted_score = self._weighted_score(scores, request.weights)
        confidence = self._confidence(scores, request.evidence_sources)
        weakest = min(scores, key=lambda score: (score.score, score.confidence)).dimension
        if gates.evidence == GateResult.FAIL:
            return Decision(VerdictLabel.INSUFFICIENT_EVIDENCE, weighted_score, confidence, weakest)
        if gates.feasibility == GateResult.FAIL:
            return Decision(VerdictLabel.NO_GO, weighted_score, confidence, weakest)
        if gates.risk == GateResult.FAIL or gates.duplicate == GateResult.FAIL:
            return Decision(VerdictLabel.NO_GO, weighted_score, confidence, weakest)
        if confidence < request.thresholds.min_confidence:
            return Decision(VerdictLabel.INSUFFICIENT_EVIDENCE, weighted_score, confidence, weakest)
        floor_breach = any(
            next(score.score for score in scores if score.dimension == dimension)
            < request.thresholds.floor
            for dimension in FIRST_FIVE
        )
        if weighted_score >= request.thresholds.t_go and not floor_breach:
            return Decision(VerdictLabel.GO, weighted_score, confidence, None)
        if weighted_score >= request.thresholds.t_no or floor_breach:
            return Decision(VerdictLabel.PIVOT, weighted_score, confidence, weakest)
        return Decision(VerdictLabel.NO_GO, weighted_score, confidence, weakest)

    def _sensitivity(
        self,
        request: VerdictRequest,
        scores: tuple[DimensionScore, ...],
        gates: VerdictGates,
        base_verdict: VerdictLabel,
    ) -> SensitivityReport:
        if GateResult.FAIL in (gates.evidence, gates.feasibility, gates.risk):
            return SensitivityReport(runs=0, flipped=0)
        variants: list[tuple[str, VerdictLabel]] = []
        for dimension in DimensionName:
            for direction in (-1, 1):
                weights = self._move_weight(request.weights, dimension, direction)
                variant_request = request.model_copy(update={"weights": weights})
                variant = self._decide(variant_request, scores, gates)
                variants.append((f"weight:{dimension.value}:{direction * 20:+d}%", variant.verdict))
        least_confident = min(scores, key=lambda score: score.confidence).dimension
        for direction in (-1, 1):
            changed = tuple(
                score.model_copy(
                    update={
                        "score": max(
                            0.0,
                            min(
                                5.0,
                                score.score + direction
                                if score.dimension == least_confident
                                else score.score,
                            ),
                        ),
                    }
                )
                for score in scores
            )
            variants.append(
                (
                    f"score:{least_confident.value}:{direction:+d}",
                    self._decide(request, changed, self._gates(request, changed)).verdict,
                )
            )
        flips = [name for name, verdict in variants if verdict != base_verdict]
        return SensitivityReport(runs=len(variants), flipped=len(flips), flips=flips)

    @staticmethod
    def _move_weight(
        weights: VerdictWeights, dimension: DimensionName, direction: int
    ) -> VerdictWeights:
        values = {key: float(value) for key, value in weights.model_dump().items()}
        target = dimension.value
        old_target = values[target]
        delta = old_target * 0.2 * direction
        values[target] = old_target + delta
        others = [key for key in values if key != target]
        total_others = sum(values[key] for key in others)
        if total_others <= 0:
            return weights
        for key in others:
            values[key] -= delta * (values[key] / total_others)
        return VerdictWeights(**values)

    def _what_would_make_go(
        self,
        request: VerdictRequest,
        scores: tuple[DimensionScore, ...],
        gates: VerdictGates,
        decision: Decision,
    ) -> list[WhatWouldMakeGo]:
        if decision.verdict == VerdictLabel.GO:
            return []

        def proposal(
            change: str,
            candidate_request: VerdictRequest,
            candidate_scores: tuple[DimensionScore, ...],
        ) -> list[WhatWouldMakeGo]:
            candidate_gates = self._gates(candidate_request, candidate_scores)
            candidate = self._decide(candidate_request, candidate_scores, candidate_gates)
            return [
                WhatWouldMakeGo(
                    change=change,
                    new_score=round(candidate.score, 4),
                    new_verdict=candidate.verdict,
                )
            ]

        if gates.evidence == GateResult.FAIL:
            min_sources = request.thresholds.min_evidence_sources
            min_platforms = request.thresholds.min_evidence_platforms
            candidate_request = request.model_copy(
                update={
                    "evidence_sources": max(min_sources, request.evidence_sources),
                    "evidence_platforms": max(min_platforms, request.evidence_platforms),
                }
            )
            return proposal(
                f"Add at least {min_sources} independent sources across at least "
                f"{min_platforms} platforms.",
                candidate_request,
                scores,
            )
        if gates.feasibility == GateResult.FAIL:
            available_hours = (
                request.profile.hours_per_week
                * request.profile.weeks_available
                * request.profile.team_size
            )
            candidate_request = request.model_copy(
                update={"estimated_build_hours": float(available_hours)}
            )
            return proposal(
                "Reduce or scope the build effort to the student's available hours.",
                candidate_request,
                scores,
            )
        if gates.risk == GateResult.FAIL:
            candidate_request = request.model_copy(update={"risk_blocker": None})
            return proposal(
                "Remove or mitigate the named legal or safety blocker.",
                candidate_request,
                scores,
            )
        if gates.duplicate == GateResult.FAIL:
            cutoff = request.thresholds.duplicate_min_differentiation
            changed = tuple(
                score.model_copy(
                    update={
                        "score": max(cutoff, score.score)
                        if score.dimension == DimensionName.DIFFERENTIATION
                        else score.score
                    }
                )
                for score in scores
            )
            return proposal(
                "Differentiate the product for the same user until Differentiation "
                f"reaches {cutoff:g}.",
                request,
                changed,
            )
        if decision.confidence < request.thresholds.min_confidence:
            candidate_request = request.model_copy(
                update={"evidence_sources": max(5, request.evidence_sources)}
            )
            return proposal(
                "Add independent evidence and improve scorer confidence "
                "above the abstention threshold.",
                candidate_request,
                scores,
            )
        for increment in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0):
            for dimension in DimensionName:
                changed = tuple(
                    score.model_copy(
                        update={
                            "score": min(5.0, score.score + increment)
                            if score.dimension == dimension
                            else score.score
                        }
                    )
                    for score in scores
                )
                candidate = self._decide(request, changed, self._gates(request, changed))
                if candidate.verdict == VerdictLabel.GO:
                    return [
                        WhatWouldMakeGo(
                            change=f"Raise {dimension.value} by {increment:g} points.",
                            new_score=round(candidate.score, 4),
                            new_verdict=VerdictLabel.GO,
                        )
                    ]
        return []
