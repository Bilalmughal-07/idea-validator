"""Bounded Discover/Validate orchestration primitives.

The workflow runner is deliberately model- and transport-independent.  Callers provide small
steps with explicit input dependencies.  The runner owns retry, timeout, budget approval and
changed-input invalidation so those rules are consistent across Discover and Validate.
"""

from __future__ import annotations

import json
from _thread import LockType
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError
from dataclasses import dataclass, field
from enum import StrEnum
from hashlib import sha256
from threading import Lock
from time import monotonic
from typing import Any
from uuid import uuid4

from schemas import RunEvent, RunEventKind, RunKind, RunStatus


class StepStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class WorkflowError(RuntimeError):
    """Base class for bounded workflow failures."""


class WorkflowNotFound(WorkflowError):
    pass


class BudgetApprovalRequired(WorkflowError):
    pass


class StepTimeout(WorkflowError):
    pass


class StepRetryableError(WorkflowError):
    """A step may raise this to request a bounded retry."""


StepAction = Callable[[Mapping[str, Any]], Any]


@dataclass(frozen=True)
class StepOutput:
    value: Any
    cost_usd: float = 0.0


@dataclass(frozen=True)
class StepDefinition:
    name: str
    action: StepAction
    input_keys: tuple[str, ...] = ()
    depends_on: tuple[str, ...] = ()
    estimated_cost_usd: float = 0.0
    max_retries: int = 1
    timeout_seconds: float = 30.0

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("step name must not be blank")
        if self.estimated_cost_usd < 0:
            raise ValueError("estimated cost must be non-negative")
        if self.max_retries < 0:
            raise ValueError("max_retries must be non-negative")
        if self.timeout_seconds <= 0:
            raise ValueError("timeout must be positive")


@dataclass
class StepRecord:
    name: str
    status: StepStatus = StepStatus.PENDING
    attempts: int = 0
    output: Any = None
    error: str | None = None
    cost_usd: float = 0.0
    latency_ms: int = 0
    input_digest: str = ""


@dataclass
class WorkflowRun:
    run_id: str
    kind: RunKind
    budget_usd: float
    context: dict[str, Any]
    steps: tuple[StepDefinition, ...]
    records: dict[str, StepRecord] = field(default_factory=dict)
    events: list[RunEvent] = field(default_factory=list)
    status: RunStatus = RunStatus.QUEUED
    spent_usd: float = 0.0
    pending_cost_usd: float = 0.0
    on_event: Callable[[RunEvent], None] | None = field(default=None, repr=False, compare=False)
    _event_lock: LockType = field(default_factory=Lock, repr=False, compare=False)

    def emit(
        self,
        kind: RunEventKind,
        message: str,
        *,
        agent: str | None = None,
        cost_usd: float = 0.0,
        tool: str | None = None,
    ) -> None:
        with self._event_lock:
            if kind == RunEventKind.TOOL_CALL and self.status != RunStatus.RUNNING:
                return
            event = RunEvent(
                sequence=len(self.events) + 1,
                run_id=self.run_id,
                kind=kind,
                message=message,
                agent=agent,
                cost_usd=cost_usd,
                tool=tool,
            )
            self.events.append(event)
            if self.on_event is not None:
                self.on_event(event)


class WorkflowOrchestrator:
    """Run bounded state-machine steps and preserve replayable lifecycle events."""

    def __init__(self) -> None:
        self._runs: dict[str, WorkflowRun] = {}

    def start(
        self,
        kind: RunKind,
        context: Mapping[str, Any],
        steps: tuple[StepDefinition, ...],
        *,
        budget_usd: float,
        run_id: str | None = None,
    ) -> WorkflowRun:
        if budget_usd < 0:
            raise ValueError("budget must be non-negative")
        names = [step.name for step in steps]
        if len(names) != len(set(names)):
            raise ValueError("step names must be unique")
        known = set(names)
        if any(dependency not in known for step in steps for dependency in step.depends_on):
            raise ValueError("step dependency must name a step in the plan")
        run = WorkflowRun(
            run_id=run_id or f"run_{uuid4().hex[:12]}",
            kind=kind,
            budget_usd=budget_usd,
            context=dict(context),
            steps=steps,
            records={step.name: StepRecord(step.name) for step in steps},
        )
        run.emit(RunEventKind.RUN_STARTED, f"{kind.value} workflow accepted", agent="orchestrator")
        self._runs[run.run_id] = run
        return run

    def get(self, run_id: str) -> WorkflowRun:
        try:
            return self._runs[run_id]
        except KeyError as exc:
            raise WorkflowNotFound(run_id) from exc

    def execute(
        self,
        run_id: str,
        *,
        changed_keys: set[str] | None = None,
        approved: bool = False,
    ) -> WorkflowRun:
        run = self.get(run_id)
        if run.status == RunStatus.COMPLETED and changed_keys is None:
            return run
        if run.status == RunStatus.FAILED and changed_keys is None:
            return run
        was_waiting = run.status == RunStatus.WAITING_FOR_APPROVAL
        if was_waiting and not approved:
            return run

        if approved:
            run.pending_cost_usd = 0.0
            if was_waiting and changed_keys is None:
                changed_keys = set()
        run.status = RunStatus.RUNNING
        affected = self._affected_steps(run, changed_keys)
        for step in run.steps:
            record = run.records[step.name]
            if step.name not in affected and record.status == StepStatus.COMPLETED:
                record.status = StepStatus.SKIPPED
                run.emit(
                    RunEventKind.AGENT_COMPLETED,
                    "step reused because its inputs did not change",
                    agent=step.name,
                )
                continue
            if any(
                run.records[parent].status not in {StepStatus.COMPLETED, StepStatus.SKIPPED}
                for parent in step.depends_on
            ):
                record.status = StepStatus.FAILED
                record.error = "dependency did not complete"
                run.status = RunStatus.FAILED
                run.emit(RunEventKind.RUN_FAILED, record.error, agent=step.name)
                return run
            projected = run.spent_usd + step.estimated_cost_usd
            if projected > run.budget_usd and not approved:
                run.pending_cost_usd = step.estimated_cost_usd
                run.status = RunStatus.WAITING_FOR_APPROVAL
                run.emit(
                    RunEventKind.APPROVAL_REQUIRED,
                    (
                        f"step requires ${step.estimated_cost_usd:.4f}; budget has "
                        f"${max(0.0, run.budget_usd - run.spent_usd):.4f} remaining"
                    ),
                    agent=step.name,
                    cost_usd=step.estimated_cost_usd,
                )
                return run
            self._execute_step(run, step)
            if run.status == RunStatus.FAILED:
                return run
        run.status = RunStatus.COMPLETED
        run.emit(RunEventKind.RUN_COMPLETED, "workflow completed", agent="orchestrator")
        return run

    def _execute_step(self, run: WorkflowRun, step: StepDefinition) -> None:
        record = run.records[step.name]
        payload = dict(run.context)
        for prior in run.steps:
            prior_record = run.records[prior.name]
            if prior_record.status in {StepStatus.COMPLETED, StepStatus.SKIPPED}:
                payload[prior.name] = prior_record.output
        record.input_digest = _digest({key: payload.get(key) for key in step.input_keys})
        record.status = StepStatus.RUNNING
        run.emit(RunEventKind.AGENT_STARTED, "step started", agent=step.name)
        started = monotonic()
        last_error = "step failed"
        for attempt in range(1, step.max_retries + 2):
            record.attempts = attempt
            try:
                executor = ThreadPoolExecutor(max_workers=1)
                future = executor.submit(step.action, payload)
                try:
                    result = future.result(timeout=step.timeout_seconds)
                finally:
                    future.cancel()
                    executor.shutdown(wait=False, cancel_futures=True)
                output = result if isinstance(result, StepOutput) else StepOutput(result)
                if output.cost_usd < 0:
                    raise WorkflowError("step cost must be non-negative")
                record.output = output.value
                record.cost_usd = output.cost_usd
                record.latency_ms = int((monotonic() - started) * 1000)
                record.status = StepStatus.COMPLETED
                run.spent_usd += output.cost_usd
                run.emit(
                    RunEventKind.AGENT_COMPLETED,
                    "step completed",
                    agent=step.name,
                    cost_usd=output.cost_usd,
                )
                return
            except FutureTimeoutError:
                last_error = f"step timed out after {step.timeout_seconds:g}s"
            except StepRetryableError as exc:
                last_error = str(exc)
            except Exception as exc:  # noqa: BLE001 - boundary records all step failures
                last_error = str(exc) or exc.__class__.__name__
                break
        record.status = StepStatus.FAILED
        record.error = last_error
        record.latency_ms = int((monotonic() - started) * 1000)
        run.status = RunStatus.FAILED
        run.emit(RunEventKind.RUN_FAILED, last_error, agent=step.name)

    @staticmethod
    def _affected_steps(run: WorkflowRun, changed_keys: set[str] | None) -> set[str]:
        if changed_keys is None:
            return {step.name for step in run.steps}
        affected_keys = set(changed_keys)
        affected_steps: set[str] = set()
        for step in run.steps:
            if (
                run.records[step.name].status != StepStatus.COMPLETED
                or set(step.input_keys) & affected_keys
                or set(step.depends_on) & affected_steps
            ):
                affected_steps.add(step.name)
                affected_keys.add(step.name)
        return affected_steps


def _digest(value: Any) -> str:
    encoded = json.dumps(value, sort_keys=True, default=str, separators=(",", ":")).encode()
    return sha256(encoded).hexdigest()[:24]


__all__ = [
    "BudgetApprovalRequired",
    "StepDefinition",
    "StepOutput",
    "StepRetryableError",
    "StepStatus",
    "StepTimeout",
    "WorkflowError",
    "WorkflowNotFound",
    "WorkflowOrchestrator",
    "WorkflowRun",
]
