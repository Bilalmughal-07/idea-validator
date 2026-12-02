"""Create and resume runs using persisted M2 checkpoints."""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from schemas import (
    ApprovalRequest,
    DiscoverRequest,
    RunEvent,
    RunEventKind,
    RunKind,
    RunResult,
    RunStartedResponse,
    RunStatus,
    RunStatusResponse,
    ValidateRequest,
)
from services.agentops.src.tracing import TraceRecorder
from services.gateway.src.pipeline import GatewayPipeline
from services.orchestration.src.workflow import (
    StepDefinition,
    StepOutput,
    StepStatus,
    WorkflowOrchestrator,
)
from services.profile.src.db import build_engine, build_session_factory
from services.profile.src.run_repository import (
    MemoryRunRepository,
    RunData,
    RunRepository,
    RunVersion,
    SqlRunRepository,
)

type RunRequest = DiscoverRequest | ValidateRequest

# The two steps have bounded timeouts and no retries. A crashed worker's claim must not be reused.
RUN_DEADLINE = timedelta(minutes=2)


class ApprovalConflict(RuntimeError):
    """The approval checkpoint was already consumed or is no longer waiting."""


class RunLifecycle:
    def __init__(self, repository: RunRepository, pipeline: GatewayPipeline | None = None) -> None:
        self.repository = repository
        self._pipeline = pipeline or GatewayPipeline()

    def start(self, kind: RunKind, request: RunRequest) -> RunStartedResponse:
        run_id = f"run_{uuid4().hex}"
        checkpoint = self.repository.add(
            RunData(
                request=request,
                snapshot=RunStatusResponse(run_id=run_id, kind=kind, status=RunStatus.RUNNING),
            )
        )
        current = self._execute(checkpoint)
        return RunStartedResponse(run_id=run_id, kind=kind, status=current.status)

    def get(self, run_id: str) -> RunData | None:
        checkpoint = self.repository.get(run_id)
        if checkpoint is None:
            return None
        snapshot = checkpoint.data.snapshot
        if (
            snapshot.status == RunStatus.RUNNING
            and datetime.now(UTC) - checkpoint.updated_at > RUN_DEADLINE
        ):
            failed = self._terminal(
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
            updated = self._terminal(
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

    @staticmethod
    def _terminal(
        data: RunData, status: RunStatus, kind: RunEventKind, message: str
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
        trace = TraceRecorder(snapshot.run_id, records=list(data.trace))

        def run_pipeline(_: object) -> StepOutput:
            return StepOutput(
                self._pipeline.execute(snapshot.kind, request, run_id=snapshot.run_id, trace=trace)
            )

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

        workflow = orchestrator.execute(workflow.run_id, approved=resume_from is not None)
        result = workflow.records["run_pipeline"].output
        if result is not None and not isinstance(result, RunResult):
            raise TypeError("run pipeline returned an invalid result")
        updated = RunStatusResponse(
            run_id=snapshot.run_id,
            kind=snapshot.kind,
            status=workflow.status,
            events=workflow.events,
            verdict=result.verdict if result is not None else None,
            result=result,
            spent_usd=workflow.spent_usd,
            pending_cost_usd=workflow.pending_cost_usd,
        )
        saved = self.repository.replace(
            checkpoint, data.model_copy(update={"snapshot": updated, "trace": tuple(trace.records)})
        )
        if saved is not None:
            return saved.data.snapshot
        current = self.get(snapshot.run_id)
        if current is None:
            raise RuntimeError("run disappeared while saving its result")
        return current.snapshot


def default_run_lifecycle() -> RunLifecycle:
    url = os.getenv("RUN_DATABASE_URL", "").strip()
    repository: RunRepository = (
        SqlRunRepository(build_session_factory(build_engine(url))) if url else MemoryRunRepository()
    )
    return RunLifecycle(repository)
