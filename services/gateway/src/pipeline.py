"""Gateway-owned orchestration adapters for evidence-backed Discover and Validate runs.

The gateway owns the public workflow, while retrieval and model services remain replaceable
boundaries.  The default provider is deliberately empty: an unconfigured deployment returns an
explicit insufficient-evidence result instead of inventing market evidence.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from time import monotonic
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urldefrag
from urllib.request import Request, urlopen

from pydantic import HttpUrl, TypeAdapter

from schemas import (
    CandidateResult,
    DimensionScore,
    DiscoverRequest,
    EvidenceItem,
    GateResult,
    Goal,
    RunKind,
    RunResult,
    StudentProfile,
    TraceKind,
    ValidateRequest,
    Verdict,
    VerdictLabel,
    VerdictRequest,
    VerdictThresholds,
    VerdictWeights,
)
from services.agentops.src.tracing import TraceRecorder
from services.collection.src.policy import REDACTED_INSTRUCTION
from services.gateway.src.internal import AgentsClient, DebateRequest, VerdictClient
from services.gateway.src.verdict_cache import VerdictCache
from services.profile.src.cache import RedisCache, VersionedCache
from services.scoring.src.backends import BackendResult, ModelRouter, RemoteScorerBackend
from services.scoring.src.scorer import ScoringRequest
from services.verdict.src.engine import VerdictEngine

HTTP_URL = TypeAdapter(HttpUrl)

GOAL_WEIGHTS = {
    Goal.STARTUP: VerdictWeights(
        demand_pain=25, competition=20, differentiation=20, feasibility=15, risk=15, learning=5
    ),
    Goal.PORTFOLIO: VerdictWeights(
        demand_pain=15, competition=15, differentiation=15, feasibility=25, risk=10, learning=20
    ),
    Goal.COURSE_PROJECT: VerdictWeights(
        demand_pain=10, competition=10, differentiation=15, feasibility=35, risk=10, learning=20
    ),
}


class EvidenceProvider(Protocol):
    """Retrieval boundary used by the gateway pipeline."""

    def search(self, query: str, *, top_k: int = 5) -> list[EvidenceItem]:
        """Return only evidence that can be cited in a downstream decision."""


class EmptyEvidenceProvider:
    """Safe default when the retrieval service is not configured."""

    def search(self, query: str, *, top_k: int = 5) -> list[EvidenceItem]:
        del query, top_k
        return []


class RetrievalHTTPError(RuntimeError):
    """Raised when the configured retrieval boundary cannot be reached safely."""


class RetrievalHTTPProvider:
    """Small standard-library client for the Bilal-owned retrieval `/search` contract."""

    def __init__(self, base_url: str, *, timeout_seconds: float = 5.0) -> None:
        normalized = base_url.rstrip("/")
        if not normalized:
            raise ValueError("retrieval base URL must not be blank")
        self.base_url = normalized
        self.timeout_seconds = timeout_seconds

    def search(self, query: str, *, top_k: int = 5) -> list[EvidenceItem]:
        evidence, _ = self.search_with_coverage(query, top_k=top_k)
        return evidence

    def search_with_coverage(
        self, query: str, *, top_k: int = 5,
    ) -> tuple[list[EvidenceItem], list[str]]:
        payload = json.dumps({"query": query[:500], "top_k": top_k}).encode("utf-8")
        request = Request(
            f"{self.base_url}/search",
            data=payload,
            headers={"content-type": "application/json", "accept": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:  # noqa: S310
                body = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            raise RetrievalHTTPError("retrieval service is unavailable") from exc

        results = body.get("results")
        if not isinstance(results, list):
            raise RetrievalHTTPError("retrieval response has no results list")
        coverage = body.get("coverage_gaps", [])
        if not isinstance(coverage, list) or not all(isinstance(tag, str) for tag in coverage):
            raise RetrievalHTTPError("retrieval response has invalid coverage")
        return [_evidence_from_retrieval(item) for item in results[:top_k]], coverage


@dataclass(frozen=True)
class PipelineDependencies:
    evidence_provider: EvidenceProvider
    scorer: ScoringBoundary
    verdict_engine: VerdictBoundary
    estimated_build_hours: float = 24.0
    verdict_thresholds: VerdictThresholds = field(default_factory=VerdictThresholds)
    goal_weights: dict[Goal, VerdictWeights] = field(default_factory=GOAL_WEIGHTS.copy)
    agents: AgentsClient | None = None
    verdict_cache: VerdictCache | None = None


class ScoringBoundary(Protocol):
    def score(self, request: ScoringRequest) -> BackendResult: ...


class VerdictBoundary(Protocol):
    def evaluate(self, request: VerdictRequest) -> Verdict: ...


class ScoringServiceClient:
    """Preserve the deployed scoring service's model and fallback metadata."""

    def __init__(self, url: str, *, timeout_seconds: float = 5.0) -> None:
        self._client = RemoteScorerBackend(url, timeout_seconds=timeout_seconds)

    def score(self, request: ScoringRequest) -> BackendResult:
        response = self._client.score(request)
        return BackendResult(response, response.backend, response.fallback_used)


def default_dependencies() -> PipelineDependencies:
    retrieval_url = os.getenv("RETRIEVAL_URL", "").strip()
    scoring_url = os.getenv("SCORING_SERVICE_URL", "").strip()
    verdict_url = os.getenv("VERDICT_SERVICE_URL", "").strip()
    thresholds = os.getenv("VERDICT_THRESHOLDS_JSON", "{}")
    configured_weights = TypeAdapter(dict[Goal, VerdictWeights]).validate_json(
        os.getenv("VERDICT_GOAL_WEIGHTS_JSON", "{}"),
    )
    agents_url = os.getenv("AGENTS_SERVICE_URL", "").strip()
    redis_url = os.getenv("VERDICT_CACHE_REDIS_URL", "").strip()
    provider: EvidenceProvider = (
        RetrievalHTTPProvider(retrieval_url) if retrieval_url else EmptyEvidenceProvider()
    )
    return PipelineDependencies(
        evidence_provider=provider,
        scorer=(
            ScoringServiceClient(
                scoring_url,
                timeout_seconds=float(os.getenv("SCORING_TIMEOUT_SECONDS", "5")),
            )
            if scoring_url else ModelRouter()
        ),
        verdict_engine=VerdictClient(verdict_url) if verdict_url else VerdictEngine(),
        estimated_build_hours=float(os.getenv("DEFAULT_BUILD_HOURS", "24")),
        verdict_thresholds=VerdictThresholds.model_validate_json(thresholds),
        goal_weights=GOAL_WEIGHTS | configured_weights,
        agents=AgentsClient(agents_url) if agents_url else None,
        verdict_cache=VerdictCache(VersionedCache(RedisCache(redis_url))) if redis_url else None,
    )


class GatewayPipeline:
    """Execute the evidence -> score -> deterministic verdict boundary."""

    def __init__(self, dependencies: PipelineDependencies | None = None) -> None:
        self.dependencies = dependencies or default_dependencies()

    def execute(
        self,
        kind: RunKind,
        request: DiscoverRequest | ValidateRequest,
        *,
        run_id: str,
        trace: TraceRecorder | None = None,
        on_tool: Callable[[str, str], None] | None = None,
        on_verdict_input: Callable[[VerdictRequest], None] | None = None,
    ) -> RunResult:
        query = _query_for(kind, request)
        if on_tool is not None:
            on_tool("retrieval", "search_kb")
        evidence, gaps = self._search_with_coverage(query, trace=trace)
        seen_gaps = ", ".join(gap.replace("_", " ") for gap in gaps)
        gap_note = (
            f"The recent corpus has no dated cards tagged {seen_gaps}. "
            "Confirm this niche with additional sources."
        ) if gaps else ""
        if isinstance(request, ValidateRequest):
            ideas = [request.idea]
        else:
            ideas = _candidate_hypotheses(query, evidence, gap_note=gap_note)

        if not evidence or not ideas:
            if trace is not None:
                trace.record(
                    agent="orchestrator",
                    kind=TraceKind.DECISION,
                    input={"evidence_count": len(evidence), "candidate_count": len(ideas)},
                    output={"outcome": "insufficient_evidence"},
                )
            return RunResult(
                outcome="insufficient_evidence",
                query=query,
                candidates=[],
                evidence=evidence,
                reason=(
                    "No citable retrieval evidence was available; the workflow abstained without "
                    f"inventing scores or ideas. {gap_note}"
                ).strip(),
            )

        candidates: list[CandidateResult] = []
        backend_by_idea: dict[str, tuple[str, bool]] = {}
        for index, idea in enumerate(ideas, start=1):
            idea_id = (
                request.idea_card_id
                if isinstance(request, ValidateRequest) and request.idea_card_id
                else f"idea_{run_id}_{index}"
            )
            title = (
                _discover_title(query, evidence[index - 1])
                if kind == RunKind.DISCOVER
                else _title_for(idea)
            )
            if not isinstance(request, ValidateRequest) and not self._debate(
                idea_id, evidence[index - 1], evidence, trace, on_tool,
            ):
                continue
            if on_tool is not None:
                on_tool("scoring", "score")
            started = monotonic()
            scoring_result = self.dependencies.scorer.score(
                ScoringRequest(
                    idea_id=idea_id,
                    run_id=run_id,
                    idea=idea,
                    profile=request.profile,
                    evidence=evidence,
                )
            )
            if trace is not None:
                trace.record(
                    agent="scoring",
                    kind=TraceKind.LLM_CALL,
                    input={
                        "idea_id": idea_id,
                        "evidence_ids": [item.evidence_id for item in evidence],
                    },
                    output={
                        "dimensions": [
                            score.dimension.value for score in scoring_result.response.scores
                        ],
                        "abstained": [
                            dimension.value
                            for dimension in scoring_result.response.abstained_dimensions
                        ],
                        "fallback_used": scoring_result.fallback_used,
                        "fallback_reason": scoring_result.response.fallback_reason,
                        "rubric_versions": scoring_result.response.rubric_versions,
                        "prompt_version": scoring_result.response.prompt_version,
                    },
                    model=scoring_result.backend,
                    tokens_in=scoring_result.response.tokens_in,
                    tokens_out=scoring_result.response.tokens_out,
                    latency_ms=round((monotonic() - started) * 1000),
                    cache_hit=False,
                )
            backend_by_idea[idea_id] = _backend_metadata(scoring_result)
            if not scoring_result.response.scores:
                candidates.append(
                    CandidateResult(
                        idea_id=idea_id,
                        title=title,
                        summary=idea,
                        evidence_ids=[item.evidence_id for item in evidence],
                        rank=index,
                        reason=scoring_result.response.abstention_reason
                        or "Scoring abstained.",
                    )
                )
                continue
            if on_tool is not None:
                on_tool("verdict", "verdict")
            verdict_input = _verdict_request(
                    idea_id=idea_id,
                    run_id=run_id,
                    version=request.version if isinstance(request, ValidateRequest) else 1,
                    profile=request.profile,
                    scores=scoring_result.response.scores,
                    evidence=evidence,
                    estimated_build_hours=(
                        request.estimated_build_hours or self.dependencies.estimated_build_hours
                        if isinstance(request, ValidateRequest)
                        else self.dependencies.estimated_build_hours
                    ),
                    thresholds=self.dependencies.verdict_thresholds,
                    weights=self.dependencies.goal_weights[request.profile.goal],
                    risk_blocker=(
                        request.risk_blocker if isinstance(request, ValidateRequest) else None
                    ),
                    duplicate_product=(
                        request.duplicate_product if isinstance(request, ValidateRequest) else None
                    ),
            )
            if on_verdict_input is not None:
                on_verdict_input(verdict_input)
            cache = self.dependencies.verdict_cache
            cache_key = cache.key(verdict_input) if cache else None
            verdict = cache.read(cache_key, verdict_input) if cache and cache_key else None
            cache_hit = verdict is not None
            if verdict is None:
                verdict = self.dependencies.verdict_engine.evaluate(verdict_input)
                if cache and cache_key:
                    cache.write(cache_key, verdict)
            if trace is not None:
                trace.record(
                    agent="verdict",
                    kind=TraceKind.DECISION,
                    input={"idea_id": verdict.idea_id, "score_count": len(verdict.scores)},
                    output={
                        "verdict": verdict.verdict.value,
                        "score": verdict.score,
                        "confidence": verdict.confidence,
                        "gates": verdict.gates.model_dump(mode="json"),
                    },
                    model=verdict.versions["engine"],
                    cache_hit=cache_hit,
                )
            candidates.append(
                CandidateResult(
                    idea_id=verdict.idea_id,
                    title=title,
                    summary=idea,
                    evidence_ids=[item.evidence_id for item in evidence],
                    rank=index,
                    score=verdict.score,
                    verdict=verdict.verdict,
                    verdict_details=verdict,
                    reason=_insufficient_evidence_reason(verdict) or verdict.gate_explanations.get(
                        "evidence", "Deterministic verdict computed from cited evidence."
                    ),
                )
            )

        if not candidates:
            return RunResult(
                outcome="insufficient_evidence", query=query, candidates=[], evidence=evidence,
                reason="No proposed idea survived the evidence debate.",
            )
        candidates.sort(key=_candidate_merit)
        ranked = [idea.model_copy(update={"rank": rank}) for rank, idea in enumerate(candidates, 1)]
        best = ranked[0]
        backend_name, fallback_used = backend_by_idea[best.idea_id]
        reason = (
            _insufficient_evidence_reason(best.verdict_details)
            if best.verdict_details is not None
            else "The scorer abstained for every candidate."
        )
        return RunResult(
            outcome="completed" if best.verdict_details is not None else "insufficient_evidence",
            query=query,
            candidates=ranked,
            evidence=evidence,
            verdict=best.verdict_details,
            backend=backend_name,
            fallback_used=fallback_used,
            reason=" ".join(filter(None, (reason, gap_note))) or None,
        )

    def _debate(
        self, idea_id: str, claim: EvidenceItem, evidence: list[EvidenceItem],
        trace: TraceRecorder | None, on_tool: Callable[[str, str], None] | None,
    ) -> bool:
        agents = self.dependencies.agents
        min_sources = self.dependencies.verdict_thresholds.min_evidence_sources
        if agents is None or len(evidence) < min_sources:
            return True  # M11 explains thin evidence using the same gate as Validate.
        statement = _compact_excerpt(claim.quote, 160)
        if not statement:
            return False
        by_id = {item.evidence_id: item.quote for item in evidence}
        if on_tool is not None:
            on_tool("agents", "debate")
        started = monotonic()
        result = agents.debate(DebateRequest(
            idea_id=idea_id, statement=statement,
            evidence_ids=list(by_id), evidence=by_id,
        ))
        if trace is not None:
            trace.record(
                agent="agents", kind=TraceKind.TOOL_CALL, tool="debate",
                input={"idea_id": idea_id, "evidence_ids": list(by_id)},
                output=result.model_dump(mode="json"),
                latency_ms=round((monotonic() - started) * 1000),
            )
        return result.status == "ACCEPTED"

    def _search_with_coverage(
        self, query: str, *, trace: TraceRecorder | None = None,
    ) -> tuple[list[EvidenceItem], list[str]]:
        started = monotonic()
        try:
            provider = self.dependencies.evidence_provider
            if isinstance(provider, RetrievalHTTPProvider):
                evidence, gaps = provider.search_with_coverage(query, top_k=5)
            else:
                evidence, gaps = provider.search(query, top_k=5), []
            if trace is not None:
                trace.record(
                    agent="retrieval",
                    kind=TraceKind.TOOL_CALL,
                    tool="search_kb",
                    input={"query": query, "top_k": 5},
                    output={
                        "evidence_ids": [item.evidence_id for item in evidence],
                        "coverage_gaps": gaps,
                    },
                    latency_ms=round((monotonic() - started) * 1000),
                )
                redacted = [
                    item.evidence_id for item in evidence if REDACTED_INSTRUCTION in item.quote
                ]
                if redacted:
                    trace.record(
                        agent="guardrails", kind=TraceKind.DECISION,
                        input={"source": "retrieval"},
                        output={
                            "action": "removed_untrusted_instruction",
                            "evidence_ids": redacted,
                        },
                    )
            return evidence, gaps
        except (RetrievalHTTPError, KeyError, TypeError, ValueError):
            if trace is not None:
                trace.record(
                    agent="retrieval",
                    kind=TraceKind.TOOL_CALL,
                    tool="search_kb",
                    input={"query": query, "top_k": 5},
                    output={"evidence_ids": []},
                    error="retrieval service is unavailable",
                    latency_ms=round((monotonic() - started) * 1000),
                )
            return [], []


def _query_for(kind: RunKind, request: DiscoverRequest | ValidateRequest) -> str:
    if isinstance(request, ValidateRequest):
        return request.idea
    return request.niche or ", ".join(request.profile.interests) or "student product problems"


def _candidate_hypotheses(
    query: str, evidence: Sequence[EvidenceItem], *, gap_note: str = "",
) -> list[str]:
    return [
        (
            f"Explore a {query} tool around this observation from {item.source}: "
            f"{_compact_excerpt(item.quote, 160)}"
            + (f" Research to do: {gap_note}" if gap_note else "")
        )
        for item in evidence[:3]
    ]


def _compact_excerpt(text: str, limit: int) -> str:
    words = " ".join(text.split())
    if len(words) <= limit:
        return words
    return words[:limit].rsplit(" ", 1)[0] + "…"


def _discover_title(query: str, evidence: EvidenceItem) -> str:
    return f"{_compact_excerpt(query, 55)} · {_compact_excerpt(evidence.quote, 75)}"


def _candidate_merit(candidate: CandidateResult) -> tuple[int, float, float]:
    order = {
        VerdictLabel.GO: 0,
        VerdictLabel.PIVOT: 1,
        VerdictLabel.NO_GO: 2,
        VerdictLabel.INSUFFICIENT_EVIDENCE: 3,
        None: 4,
    }
    score = candidate.score if candidate.score is not None else -1.0
    confidence = candidate.verdict_details.confidence if candidate.verdict_details else 0.0
    return order[candidate.verdict], -score, -confidence


def _title_for(idea: str) -> str:
    return idea[:80].rstrip(" .") or "Evidence-backed idea"


def _backend_metadata(result: BackendResult) -> tuple[str, bool]:
    return result.backend, result.fallback_used


def _insufficient_evidence_reason(verdict: Verdict) -> str | None:
    if verdict.verdict != VerdictLabel.INSUFFICIENT_EVIDENCE:
        return None
    if verdict.gates.evidence == GateResult.FAIL:
        return (
            f"Need at least {verdict.thresholds.min_evidence_sources} independent sources across "
            f"at least {verdict.thresholds.min_evidence_platforms} platforms. "
            f"Found {verdict.gate_explanations['evidence']}."
        )
    return f"Score confidence is below the required {verdict.thresholds.min_confidence:g}."


def _verdict_request(
    *,
    idea_id: str,
    run_id: str,
    version: int = 1,
    profile: StudentProfile,
    scores: list[DimensionScore],
    evidence: Sequence[EvidenceItem],
    estimated_build_hours: float,
    thresholds: VerdictThresholds,
    weights: VerdictWeights,
    risk_blocker: str | None = None,
    duplicate_product: str | None = None,
) -> VerdictRequest:
    cited_ids = {evidence_id for score in scores for evidence_id in score.evidence_ids}
    platform_by_url: dict[str, str] = {}
    for item in evidence:
        if item.evidence_id in cited_ids:
            document_url, _ = urldefrag(str(item.url))
            platform_by_url.setdefault(document_url, item.source.casefold())

    return VerdictRequest(
        idea_id=idea_id,
        run_id=run_id,
        version=version,
        profile=profile,
        scores=scores,
        weights=weights,
        thresholds=thresholds,
        evidence_sources=len(platform_by_url),
        evidence_platforms=len(set(platform_by_url.values())),
        estimated_build_hours=estimated_build_hours,
        risk_blocker=risk_blocker,
        duplicate_product=duplicate_product,
        same_user_duplicate=duplicate_product is not None,
    )


def _evidence_from_retrieval(payload: Any) -> EvidenceItem:
    if not isinstance(payload, dict):
        raise RetrievalHTTPError("retrieval result is not an object")
    raw_retrieved_at = payload.get("published_at")
    if isinstance(raw_retrieved_at, datetime):
        retrieved_at = raw_retrieved_at
    elif isinstance(raw_retrieved_at, str):
        retrieved_at = datetime.fromisoformat(raw_retrieved_at.replace("Z", "+00:00"))
    else:
        retrieved_at = datetime.now(UTC)
    return EvidenceItem(
        evidence_id=str(payload["evidence_id"]),
        card_id=str(payload["card_id"]),
        quote=str(payload.get("text", ""))[:5_000],
        source=str(payload["source"]),
        url=HTTP_URL.validate_python(str(payload["url"])),
        retrieved_at=retrieved_at,
    )


__all__ = [
    "EmptyEvidenceProvider",
    "EvidenceProvider",
    "GatewayPipeline",
    "PipelineDependencies",
    "RetrievalHTTPError",
    "RetrievalHTTPProvider",
    "default_dependencies",
]
