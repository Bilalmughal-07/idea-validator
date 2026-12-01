from time import sleep

from schemas import RunEventKind, RunKind, RunStatus
from services.orchestration.src.workflow import (
    StepDefinition,
    StepOutput,
    StepRetryableError,
    StepStatus,
    WorkflowOrchestrator,
)


def test_retry_and_dependency_outputs_are_recorded() -> None:
    attempts = {"collect": 0}

    def collect(_: object) -> StepOutput:
        attempts["collect"] += 1
        if attempts["collect"] == 1:
            raise StepRetryableError("temporary source failure")
        return StepOutput(["e1", "e2"], cost_usd=0.2)

    def summarize(context: dict[str, object]) -> str:
        return f"{len(context['collect'])} evidence items"

    runner = WorkflowOrchestrator()
    run = runner.start(
        RunKind.DISCOVER,
        {"niche": "education"},
        (
            StepDefinition("collect", collect, input_keys=("niche",), max_retries=1),
            StepDefinition("summarize", summarize, depends_on=("collect",)),
        ),
        budget_usd=1.0,
    )

    result = runner.execute(run.run_id)

    assert result.status == RunStatus.COMPLETED
    assert result.records["collect"].attempts == 2
    assert result.records["summarize"].output == "2 evidence items"
    assert any(event.kind == RunEventKind.RUN_COMPLETED for event in result.events)


def test_budget_pauses_before_expensive_step_and_approval_resumes() -> None:
    calls: list[str] = []

    def cheap(_: object) -> str:
        calls.append("cheap")
        return "ok"

    def expensive(_: object) -> str:
        calls.append("expensive")
        return "done"

    runner = WorkflowOrchestrator()
    run = runner.start(
        RunKind.VALIDATE,
        {},
        (
            StepDefinition("cheap", cheap, estimated_cost_usd=0.2),
            StepDefinition("expensive", expensive, estimated_cost_usd=1.0),
        ),
        budget_usd=0.5,
    )

    paused = runner.execute(run.run_id)
    assert paused.status == RunStatus.WAITING_FOR_APPROVAL
    assert calls == ["cheap"]
    assert paused.records["expensive"].status == StepStatus.PENDING
    assert any(event.kind == RunEventKind.APPROVAL_REQUIRED for event in paused.events)

    completed = runner.execute(run.run_id, approved=True)
    assert completed.status == RunStatus.COMPLETED
    assert calls == ["cheap", "expensive"]


def test_approved_step_can_depend_on_a_reused_completed_step() -> None:
    calls: list[str] = []

    def accept(_: object) -> str:
        calls.append("accept")
        return "accepted"

    def expensive(context: dict[str, object]) -> str:
        calls.append("expensive")
        return f"{context['accept']}-complete"

    runner = WorkflowOrchestrator()
    run = runner.start(
        RunKind.VALIDATE,
        {},
        (
            StepDefinition("accept", accept),
            StepDefinition(
                "expensive",
                expensive,
                depends_on=("accept",),
                estimated_cost_usd=1.0,
            ),
        ),
        budget_usd=0.5,
    )

    assert runner.execute(run.run_id).status == RunStatus.WAITING_FOR_APPROVAL
    completed = runner.execute(run.run_id, approved=True)

    assert completed.status == RunStatus.COMPLETED
    assert completed.records["accept"].status == StepStatus.SKIPPED
    assert completed.records["expensive"].output == "accepted-complete"
    assert calls == ["accept", "expensive"]


def test_changed_input_reruns_only_affected_steps() -> None:
    calls: list[str] = []

    def first(context: dict[str, object]) -> str:
        calls.append("first")
        return str(context["profile"])

    def independent(_: object) -> str:
        calls.append("independent")
        return "stable"

    def dependent(context: dict[str, object]) -> str:
        calls.append("dependent")
        return f"{context['first']}-done"

    runner = WorkflowOrchestrator()
    run = runner.start(
        RunKind.VALIDATE,
        {"profile": "v1", "other": "same"},
        (
            StepDefinition("first", first, input_keys=("profile",)),
            StepDefinition("independent", independent, input_keys=("other",)),
            StepDefinition("dependent", dependent, depends_on=("first",)),
        ),
        budget_usd=2.0,
    )
    runner.execute(run.run_id)
    calls.clear()

    rerun = runner.execute(run.run_id, changed_keys={"profile"})

    assert rerun.status == RunStatus.COMPLETED
    assert calls == ["first", "dependent"]
    assert rerun.records["independent"].status == StepStatus.SKIPPED


def test_timeout_fails_after_bounded_retries() -> None:
    def slow(_: object) -> str:
        sleep(0.05)
        return "late"

    runner = WorkflowOrchestrator()
    run = runner.start(
        RunKind.DISCOVER,
        {},
        (StepDefinition("slow", slow, timeout_seconds=0.001, max_retries=1),),
        budget_usd=1.0,
    )

    result = runner.execute(run.run_id)

    assert result.status == RunStatus.FAILED
    assert result.records["slow"].attempts == 2
    assert "timed out" in (result.records["slow"].error or "")
