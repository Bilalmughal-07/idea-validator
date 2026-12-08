"""Create and resume runs using persisted M2 checkpoints."""

from __future__ import annotations

import os
import re
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from schemas import (
    ApprovalRequest,
    ClaimReview,
    ClarificationAnswer,
    ObjectionApplication,
    RunEvent,
    RunEventKind,
    RunKind,
    RunResult,
    RunStartedResponse,
    RunStatus,
    RunStatusResponse,
    TraceKind,
    TraceRecord,
    ValidateRequest,
    Verdict,
    VerdictRequest,
    WhatIfApplication,
)
from services.agentops.src.overview import read_overview
from services.agentops.src.tracing import TraceRecorder
from services.gateway.src.internal import ApprovalConflict as ApprovalConflict
from services.gateway.src.internal import (
    ChallengeConflict,
    ClarificationConflict,
    RevisionConflict,
    RunRequest,
)
from services.gateway.src.pipeline import (
    GatewayPipeline,
    _candidate_merit,
    _insufficient_evidence_reason,
)
from services.orchestration.src.workflow import (
    StepDefinition,
    StepOutput,
    StepStatus,
    WorkflowOrchestrator,
)
from services.profile.src.run_repository import (
    RunData,
    RunRepository,
    RunTotals,
    RunVersion,
    default_run_repository,
)

# The two steps have bounded timeouts and no retries. A crashed worker's claim must not be reused.
RUN_DEADLINE = timedelta(minutes=2)
VALIDATION_QUESTION = "Who would use this, and what problem are they trying to solve?"
GENERIC_IDEA_WORDS = {
    "and", "app", "application", "assistant", "better", "build", "create", "for", "good",
    "help", "idea", "make", "new", "people", "platform", "project", "quick", "service",
    "simple", "software", "something", "solution", "the", "thing", "tool", "use", "useful",
    "want", "web", "website", "with",
}


def _needs_clarification(idea: str) -> bool:
    words = set(re.findall(r"[^\W\d_]{3,}", idea.casefold()))
    return len(words - GENERIC_IDEA_WORDS) < 3


class RunLifecycle:
    def __init__(self, repository: RunRepository, pipeline: GatewayPipeline | None = None) -> None:
        self.repository = repository
        self._pipeline = pipeline or GatewayPipeline()

    def check(self) -> None:
        self.repository.check()

    def totals(self) -> RunTotals:
        return self.repository.totals()

    def overview(self) -> dict[str, Any]:
        return read_overview(self.repository)

    def status(self, run_id: str) -> RunStatusResponse | None:
        run = self.get(run_id)
        return run.snapshot if run is not None else None

    def trace(self, run_id: str) -> tuple[TraceRecord, ...] | None:
        run = self.get(run_id)
        return run.trace if run is not None else None

    def history(self, owner_id: str) -> list[RunStatusResponse]:
        return [run.snapshot for run in self.repository.history(owner_id)]

    def record_challenge(self, run_id: str, review: ClaimReview) -> RunStatusResponse | None:
        for _ in range(5):
            checkpoint = self.repository.get(run_id)
            if checkpoint is None:
                return None
            snapshot = checkpoint.data.snapshot
            verdicts = [snapshot.verdict]
            if snapshot.result is not None:
                verdicts.extend(
                    candidate.verdict_details for candidate in snapshot.result.candidates
                )
            verdict = next(
                (item for item in verdicts if item and item.idea_id == review.idea_id),
                None,
            )
            if snapshot.status != RunStatus.COMPLETED or verdict is None:
                raise ChallengeConflict
            score = next(item for item in verdict.scores if item.dimension == review.dimension)
            if review.claim != score.reason or review.evidence_ids != score.evidence_ids:
                raise ChallengeConflict
            prior = [
                item for item in snapshot.challenge_reviews
                if (item.idea_id, item.dimension) != (review.idea_id, review.dimension)
            ]
            revised = snapshot.model_copy(update={"challenge_reviews": [*prior, review]})
            saved = self.repository.replace(
                checkpoint, checkpoint.data.model_copy(update={"snapshot": revised}),
            )
            if saved is not None:
                return saved.data.snapshot
        raise ChallengeConflict

    def apply_objection(
        self, run_id: str, application: ObjectionApplication
    ) -> RunStatusResponse | None:
        parent = self.repository.get(run_id)
        if parent is None:
            return None
        data = parent.data
        previous = data.snapshot
        review = application.review
        if (
            previous.status != RunStatus.COMPLETED
            or previous.result is None
            or previous.verdict is None
            or data.next_run_id is not None
            or review.action != "remove"
            or application.adjustment.dimension != review.dimension
        ):
            raise ChallengeConflict
        original_input = data.verdict_inputs.get(review.idea_id)
        if original_input is None:
            raise ChallengeConflict
        original_score = next(
            item for item in original_input.scores if item.dimension == review.dimension
        )
        if (
            review.claim != original_score.reason
            or review.evidence_ids != original_score.evidence_ids
        ):
            raise ChallengeConflict

        new_run_id = f"run_{uuid4().hex}"
        new_version = previous.verdict.version + 1
        inputs: dict[str, VerdictRequest] = {}
        evaluated: dict[str, Verdict] = {}
        trace = TraceRecorder(new_run_id)
        for candidate in previous.result.candidates:
            source = data.verdict_inputs.get(candidate.idea_id)
            if source is None:
                continue
            adjustments = list(source.accepted_challenges)
            if candidate.idea_id == review.idea_id:
                adjustments.append(application.adjustment)
            current = source.model_copy(update={
                "run_id": new_run_id,
                "version": new_version,
                "accepted_challenges": adjustments,
            })
            inputs[candidate.idea_id] = current
            verdict = self._pipeline.dependencies.verdict_engine.evaluate(current)
            evaluated[candidate.idea_id] = verdict
            trace.record(
                agent="verdict", kind=TraceKind.DECISION,
                input={"idea_id": candidate.idea_id, "challenge_count": len(adjustments)},
                output={"verdict": verdict.verdict.value, "score": verdict.score},
                model=verdict.versions["engine"],
            )
        if review.idea_id not in evaluated:
            raise ChallengeConflict

        candidates = []
        for candidate in previous.result.candidates:
            updated_verdict = evaluated.get(candidate.idea_id)
            if updated_verdict is None:
                candidates.append(candidate)
            else:
                candidates.append(candidate.model_copy(update={
                    "verdict_details": updated_verdict,
                    "verdict": updated_verdict.verdict,
                    "score": updated_verdict.score,
                    "reason": _insufficient_evidence_reason(updated_verdict)
                    or updated_verdict.gate_explanations.get(
                        "evidence", "Deterministic verdict computed from cited evidence."
                    ),
                }))
        candidates.sort(key=_candidate_merit)
        ranked = [item.model_copy(update={"rank": rank}) for rank, item in enumerate(candidates, 1)]
        best = ranked[0]
        result = previous.result.model_copy(update={
            "candidates": ranked,
            "verdict": best.verdict_details,
            "reason": _insufficient_evidence_reason(best.verdict_details)
            if best.verdict_details is not None else previous.result.reason,
        })
        events = [
            RunEvent(
                sequence=1, run_id=new_run_id, kind=RunEventKind.RUN_STARTED,
                agent="verdict", message="Evidence-backed objection accepted. Recomputing M11.",
            ),
            RunEvent(
                sequence=2, run_id=new_run_id, kind=RunEventKind.RUN_COMPLETED,
                agent="verdict", message="M11 recomputed the verdict from saved scores.",
            ),
        ]
        request = data.request
        if isinstance(request, ValidateRequest):
            request = request.model_copy(update={"version": new_version})
        child = RunData(
            request=request,
            snapshot=RunStatusResponse(
                run_id=new_run_id, kind=previous.kind, status=RunStatus.COMPLETED,
                parent_run_id=run_id,
                applied_change=f"Accepted objection on {review.dimension.value}",
                owner_id=previous.owner_id,
                events=events,
                verdict=best.verdict_details,
                result=result,
                challenge_reviews=[*previous.challenge_reviews, review],
            ),
            trace=tuple(trace.records),
            verdict_inputs=inputs,
        )
        created = self.repository.add_revision(parent, child)
        if created is None:
            raise ChallengeConflict
        return created.data.snapshot

    def versions(self, run_id: str) -> list[RunStatusResponse] | None:
        current = self.status(run_id)
        if current is None:
            return None
        while current.parent_run_id is not None:
            parent = self.status(current.parent_run_id)
            if parent is None or parent.owner_id != current.owner_id:
                raise RuntimeError("a validation version has an invalid parent")
            current = parent
        versions = [current]
        while True:
            checkpoint = self.repository.get(current.run_id)
            next_id = checkpoint.data.next_run_id if checkpoint is not None else None
            if next_id is None:
                break
            child = self.status(next_id)
            if (
                child is None or child.parent_run_id != current.run_id
                or child.owner_id != current.owner_id
            ):
                raise RuntimeError("a validation version has an invalid child")
            versions.append(child)
            current = child
        return versions

    def start(self, kind: RunKind, request: RunRequest) -> RunStartedResponse:
        checkpoint = self._create(kind, request, RunStatus.RUNNING)
        current = self._execute(checkpoint)
        return RunStartedResponse(run_id=current.run_id, kind=kind, status=current.status)

    def enqueue(self, kind: RunKind, request: RunRequest) -> RunStartedResponse:
        checkpoint = self._create(kind, request, RunStatus.QUEUED)
        return RunStartedResponse(run_id=checkpoint.data.snapshot.run_id, kind=kind)

    def execute_queued(self, run_id: str) -> None:
        checkpoint = self.repository.get(run_id)
        if checkpoint is None or checkpoint.data.snapshot.status != RunStatus.QUEUED:
            return
        running = checkpoint.data.snapshot.model_copy(update={"status": RunStatus.RUNNING})
        claimed = self.repository.replace(
            checkpoint, checkpoint.data.model_copy(update={"snapshot": running})
        )
        if claimed is not None:
            self._execute(claimed)

    def _create(self, kind: RunKind, request: RunRequest, status: RunStatus) -> RunVersion:
        run_id = f"run_{uuid4().hex}"
        return self.repository.add(
            RunData(
                request=request,
                snapshot=RunStatusResponse(
                    run_id=run_id, kind=kind, status=status,
                    owner_id=request.owner_id,
                ),
            )
        )

    def get(self, run_id: str) -> RunData | None:
        checkpoint = self.repository.get(run_id)
        if checkpoint is None:
            return None
        snapshot = checkpoint.data.snapshot
        if (
            snapshot.status in {RunStatus.QUEUED, RunStatus.RUNNING}
            and datetime.now(UTC) - checkpoint.updated_at > RUN_DEADLINE
        ):
            failed = self._transition(
                checkpoint.data,
                RunStatus.FAILED,
                RunEventKind.RUN_FAILED,
                "The worker stopped before recording the result. Start a new run to try again.",
            )
            updated = self.repository.replace(checkpoint, failed) or self.repository.get(run_id)
            return updated.data if updated is not None else None
        return checkpoint.data

    def approve(self, run_id: str, approval: ApprovalRequest) -> RunStatusResponse | None:
        checkpoint = self.repository.get(run_id)
        if checkpoint is None:
            return None
        data = checkpoint.data
        if data.snapshot.status != RunStatus.WAITING_FOR_APPROVAL:
            raise ApprovalConflict
        data = data.model_copy(update={"approval": approval})
        if approval.decision.value == "decline":
            updated = self._transition(
                data,
                RunStatus.CANCELLED,
                RunEventKind.RUN_CANCELLED,
                "deep-search approval was declined; no chargeable step was run",
            )
        else:
            updated = data.model_copy(
                update={
                    "snapshot": data.snapshot.model_copy(
                        update={"status": RunStatus.RUNNING, "pending_cost_usd": 0.0}
                    )
                }
            )
        claimed = self.repository.replace(checkpoint, updated)
        if claimed is None:
            raise ApprovalConflict
        if approval.decision.value == "decline":
            return claimed.data.snapshot
        return self._execute(claimed, resume_from=checkpoint.data.snapshot)

    def answer(self, run_id: str, answer: ClarificationAnswer) -> RunStatusResponse | None:
        checkpoint = self.repository.get(run_id)
        if checkpoint is None:
            return None
        if checkpoint.data.snapshot.status != RunStatus.WAITING_FOR_ANSWER:
            raise ClarificationConflict
        updated = self._transition(
            checkpoint.data.model_copy(update={"clarification": answer}),
            RunStatus.RUNNING,
            RunEventKind.CLARIFICATION_RECEIVED,
            "Clarification received. Continuing validation.",
        )
        claimed = self.repository.replace(checkpoint, updated)
        if claimed is None:
            raise ClarificationConflict
        return self._execute(claimed)

    def apply_what_if(
        self, run_id: str, application: WhatIfApplication
    ) -> RunStartedResponse | None:
        parent = self.repository.get(run_id)
        if parent is None:
            return None
        previous = parent.data
        request = previous.request
        verdict = previous.snapshot.verdict
        if (
            not isinstance(request, ValidateRequest)
            or previous.snapshot.status != RunStatus.COMPLETED
            or verdict is None
            or previous.next_run_id is not None
            or application.proposal_index >= len(verdict.what_would_make_go)
            or (
                application.revised_idea == request.idea
                and application.estimated_build_hours in {None, request.estimated_build_hours}
            )
        ):
            raise RevisionConflict
        new_run_id = f"run_{uuid4().hex}"
        revised = request.model_copy(
            update={
                "idea": application.revised_idea,
                "idea_card_id": verdict.idea_id,
                "version": verdict.version + 1,
                "estimated_build_hours": application.estimated_build_hours
                if application.estimated_build_hours is not None else request.estimated_build_hours,
            }
        )
        change = verdict.what_would_make_go[application.proposal_index].change
        if (
            application.revised_idea == request.idea
            and application.estimated_build_hours is not None
        ):
            child = self._revise_build_estimate(previous, revised, new_run_id, change)
            if self.repository.add_revision(parent, child) is None:
                raise RevisionConflict
            return RunStartedResponse(
                run_id=new_run_id, kind=RunKind.VALIDATE, status=RunStatus.COMPLETED,
            )
        child = RunData(
            request=revised,
            snapshot=RunStatusResponse(
                run_id=new_run_id,
                kind=RunKind.VALIDATE,
                status=RunStatus.QUEUED,
                parent_run_id=run_id,
                applied_change=change,
                owner_id=previous.snapshot.owner_id,
            ),
        )
        created = self.repository.add_revision(parent, child)
        if created is None:
            raise RevisionConflict
        return RunStartedResponse(run_id=new_run_id, kind=RunKind.VALIDATE)

    def _revise_build_estimate(
        self, parent: RunData, revised: ValidateRequest, run_id: str, change: str,
    ) -> RunData:
        snapshot = parent.snapshot
        if snapshot.result is None or snapshot.verdict is None:
            raise RevisionConflict
        original = parent.verdict_inputs.get(snapshot.verdict.idea_id)
        if original is None or revised.estimated_build_hours is None:
            raise RevisionConflict
        updated = original.model_copy(update={
            "run_id": run_id, "version": revised.version,
            "estimated_build_hours": revised.estimated_build_hours,
        })
        verdict = self._pipeline.dependencies.verdict_engine.evaluate(updated)
        reason = _insufficient_evidence_reason(verdict)
        candidates = [
            candidate.model_copy(update={
                "verdict_details": verdict, "verdict": verdict.verdict, "score": verdict.score,
                "reason": reason or verdict.gate_explanations["feasibility"],
            })
            for candidate in snapshot.result.candidates
        ]
        trace = TraceRecorder(run_id)
        trace.record(
            agent="verdict", kind=TraceKind.DECISION,
            input={"estimated_build_hours": revised.estimated_build_hours},
            output={"verdict": verdict.verdict.value, "reused_steps": ["retrieval", "scoring"]},
            model=verdict.versions["engine"],
        )
        event = RunEvent(
            sequence=1, run_id=run_id, kind=RunEventKind.RUN_COMPLETED,
            agent="verdict", message="Reused evidence and scores. Rechecked the build estimate.",
        )
        return RunData(
            request=revised,
            snapshot=RunStatusResponse(
                run_id=run_id, kind=RunKind.VALIDATE, status=RunStatus.COMPLETED,
                owner_id=snapshot.owner_id, parent_run_id=snapshot.run_id, applied_change=change,
                events=[event], verdict=verdict, challenge_reviews=snapshot.challenge_reviews,
                result=snapshot.result.model_copy(update={
                    "verdict": verdict, "candidates": candidates, "reason": reason,
                }),
            ),
            verdict_inputs={verdict.idea_id: updated},
            trace=tuple(trace.records),
            clarification=parent.clarification,
        )

    @staticmethod
    def _transition(
        data: RunData,
        status: RunStatus,
        kind: RunEventKind,
        message: str,
        *,
        question: str | None = None,
    ) -> RunData:
        snapshot = data.snapshot
        event = RunEvent(
            sequence=len(snapshot.events) + 1,
            run_id=snapshot.run_id,
            kind=kind,
            message=message,
            agent="gateway",
        )
        return data.model_copy(
            update={
                "snapshot": snapshot.model_copy(
                    update={
                        "events": [*snapshot.events, event],
                        "status": status,
                        "pending_cost_usd": 0.0,
                        "clarification_question": question,
                    }
                )
            }
        )

    def _execute(
        self, checkpoint: RunVersion, *, resume_from: RunStatusResponse | None = None
    ) -> RunStatusResponse:
        data = checkpoint.data
        snapshot = data.snapshot
        request = data.request
        if isinstance(request, ValidateRequest):
            if data.clarification is not None:
                answer = data.clarification
                idea = (
                    f"{request.idea[:120]}\nAudience: {answer.audience}\nProblem: {answer.problem}"
                )
                request = request.model_copy(update={"idea": idea})
            elif _needs_clarification(request.idea):
                paused = self._transition(
                    data,
                    RunStatus.WAITING_FOR_ANSWER,
                    RunEventKind.CLARIFICATION_REQUIRED,
                    "Validation needs a specific audience and problem before searching.",
                    question=VALIDATION_QUESTION,
                )
                saved = self.repository.replace(checkpoint, paused)
                if saved is not None:
                    return saved.data.snapshot
                waiting_snapshot = self.status(snapshot.run_id)
                if waiting_snapshot is None:
                    raise RuntimeError("run disappeared while requesting clarification")
                return waiting_snapshot
        trace = TraceRecorder(snapshot.run_id, records=list(data.trace))
        verdict_inputs = dict(data.verdict_inputs)
        initial_spend = trace.total_cost_usd

        def tool_started(agent: str, tool: str) -> None:
            workflow.emit(RunEventKind.TOOL_CALL, "tool started", agent=agent, tool=tool)

        def run_pipeline(_: object) -> StepOutput:
            result = self._pipeline.execute(
                snapshot.kind, request, run_id=snapshot.run_id, trace=trace,
                on_tool=tool_started if request.live_events else None,
                on_verdict_input=lambda value: verdict_inputs.__setitem__(value.idea_id, value),
            )
            return StepOutput(result, cost_usd=trace.total_cost_usd - initial_spend)

        def persist_event(event: RunEvent) -> None:
            nonlocal checkpoint
            current = checkpoint.data.snapshot
            cost = event.cost_usd if event.kind == RunEventKind.AGENT_COMPLETED else 0.0
            interim = current.model_copy(
                update={"events": [*current.events, event], "spent_usd": current.spent_usd + cost}
            )
            saved = self.repository.replace(
                checkpoint, checkpoint.data.model_copy(update={"snapshot": interim})
            )
            if saved is None:
                raise RuntimeError("run changed while saving a live event")
            checkpoint = saved

        accept_output = {"accepted": True, "kind": snapshot.kind.value}
        orchestrator = WorkflowOrchestrator()
        workflow = orchestrator.start(
            snapshot.kind,
            {"request": request, "kind": snapshot.kind.value},
            (
                StepDefinition(
                    "accept_request", lambda _: StepOutput(accept_output),
                    input_keys=("request",), max_retries=0,
                ),
                StepDefinition(
                    "run_pipeline", run_pipeline, input_keys=("request", "kind"),
                    depends_on=("accept_request",),
                    timeout_seconds=float(os.getenv("PIPELINE_TIMEOUT_SECONDS", "30")),
                    estimated_cost_usd=0.05 if request.deep_search else 0.0, max_retries=0,
                ),
            ),
            budget_usd=0.0,
            run_id=snapshot.run_id,
        )
        if resume_from is not None:
            workflow.status = resume_from.status
            workflow.events = list(resume_from.events)
            workflow.spent_usd = resume_from.spent_usd
            workflow.pending_cost_usd = resume_from.pending_cost_usd
            workflow.records["accept_request"].status = StepStatus.COMPLETED
            workflow.records["accept_request"].output = accept_output
        elif snapshot.events:
            workflow.events = list(snapshot.events)
        elif request.live_events:
            persist_event(workflow.events[0])
        if request.live_events:
            workflow.on_event = persist_event

        workflow = orchestrator.execute(workflow.run_id, approved=resume_from is not None)
        result = workflow.records["run_pipeline"].output
        if result is not None and not isinstance(result, RunResult):
            raise TypeError("run pipeline returned an invalid result")
        updated = RunStatusResponse(
            run_id=snapshot.run_id,
            kind=snapshot.kind,
            status=workflow.status,
            parent_run_id=snapshot.parent_run_id,
            applied_change=snapshot.applied_change,
            owner_id=snapshot.owner_id,
            events=workflow.events,
            verdict=result.verdict if result is not None else None,
            result=result,
            spent_usd=workflow.spent_usd,
            pending_cost_usd=workflow.pending_cost_usd,
        )
        saved = self.repository.replace(
            checkpoint, data.model_copy(update={
                "snapshot": updated,
                "trace": tuple(trace.records),
                "verdict_inputs": verdict_inputs,
            })
        )
        if saved is not None:
            return saved.data.snapshot
        current = self.get(snapshot.run_id)
        if current is None:
            raise RuntimeError("run disappeared while saving its result")
        return current.snapshot


def default_run_lifecycle() -> RunLifecycle:
    return RunLifecycle(default_run_repository())
