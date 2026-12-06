from __future__ import annotations

import json
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from scripts import verify_cluster, verify_network_policy, verify_rollout_policy
from scripts.deploy_staging_release import (
    StagingCluster,
    activate_schedules,
    deploy,
    recover,
    write_state,
)


def test_network_probe_uses_real_workloads_and_selected_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []

    def run(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        m5 = "deployment/tool-gateway" in command
        return subprocess.CompletedProcess(command, 0, json.dumps({
            "dns": True, "internal": True, "reachable": m5, "blocked": not m5,
        }), "")

    monkeypatch.setattr(verify_network_policy.subprocess, "run", run)
    result = verify_network_policy.verify_live_network_policy(context="kind-acceptance")
    assert result["passed"] is True
    assert len(calls) == 3
    assert all(call[:3] == ["kubectl", "--context", "kind-acceptance"] for call in calls)
    assert all("run" not in call for call in calls)


@pytest.mark.parametrize("fault", ["dns", "internal", "reachable", "exec"])
def test_network_probe_does_not_mistake_errors_for_denial(
    monkeypatch: pytest.MonkeyPatch, fault: str,
) -> None:
    def run(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        m5 = "deployment/tool-gateway" in command
        response = {"dns": True, "internal": True, "reachable": m5, "blocked": not m5}
        if not m5:
            response[fault] = fault == "reachable"
        return subprocess.CompletedProcess(
            command, 1 if fault == "exec" and not m5 else 0, json.dumps(response), "exec failed",
        )

    monkeypatch.setattr(verify_network_policy.subprocess, "run", run)
    assert not verify_network_policy.verify_live_network_policy(context="other")["passed"]


def test_cluster_gate_rejects_incomplete_healthy_inventory(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(verify_cluster.shutil, "which", lambda _name: "kubectl")

    def run(arguments: list[str], context: str | None = None) -> dict[str, object]:
        assert context == "kind-acceptance"
        if arguments[-2:] == ["-o", "json"]:
            return {"returncode": 0, "output": json.dumps({"items": [{
                "metadata": {"name": "gateway", "generation": 1},
                "spec": {"replicas": 2},
                "status": {"availableReplicas": 2, "updatedReplicas": 2, "observedGeneration": 1},
            }]})}
        return {"returncode": 0, "output": "healthy"}

    monkeypatch.setattr(verify_cluster, "run_kubectl", run)
    result = verify_cluster.live_report("idea-validator", "kind-acceptance")
    assert not result["passed"]
    assert "tool-gateway" in result["missing_or_unready_deployments"]
    assert "verdict" in result["missing_or_unready_deployments"]


def test_hpa_gate_requires_metrics_and_observed_replicas() -> None:
    no_metrics = {"returncode": 0, "output": json.dumps({"status": {
        "currentReplicas": 2, "desiredReplicas": 5,
    }})}
    assert not verify_rollout_policy._hpa_status_available(no_metrics)
    result = verify_rollout_policy._observe_hpa(
        namespace="idea-validator", initial=no_metrics,
        observation_seconds=0, timeout_seconds=1,
    )
    assert result["scale_out_observed"] is False


def cluster_mock() -> Mock:
    cluster = Mock(spec=StagingCluster("kind-acceptance"))
    cluster.context = "kind-acceptance"
    cluster.revisions.return_value = {"gateway": "3", "tool-gateway": None}
    cluster.snapshot_schedules.return_value = {
        "retrieval-evaluation": {"spec": {"suspend": True, "schedule": "47 */6 * * *"}},
    }
    return cluster


def test_schedule_apply_failure_restores_previous_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import scripts.deploy_staging_release as staging

    (tmp_path / "deployments.txt").write_text("gateway\ntool-gateway\n", encoding="utf-8")
    cluster = cluster_mock()
    monkeypatch.setattr(staging, "live_probe", lambda *_args: {"passed": True})

    def fail_schedule(path: Path) -> None:
        if path.name == "schedules.yaml":
            raise subprocess.CalledProcessError(1, ["kubectl", "apply"])

    cluster.apply.side_effect = fail_schedule
    journal = tmp_path / "state.json"
    with pytest.raises(subprocess.CalledProcessError):
        deploy(cluster, tmp_path, "education", state_path=journal)
    cluster.rollback.assert_called_once_with({"gateway": "3", "tool-gateway": None})
    assert json.loads(journal.read_text())["recovered"] is True
    patches = [call for call in cluster.run.call_args_list if "--type=json" in call.args]
    assert json.loads(patches[0].args[-1])[0]["value"]["suspend"] is True
    recover(cluster, journal)
    assert cluster.rollback.call_count == 1


def test_recovery_does_not_undo_unmutated_or_foreign_clusters(tmp_path: Path) -> None:
    cluster = cluster_mock()
    journal = tmp_path / "state.json"
    state = {"context": cluster.context, "namespace": "idea-validator", "mutation_started": False}
    write_state(journal, state)
    recover(cluster, journal)
    cluster.rollback.assert_not_called()
    state["context"] = "production"
    write_state(journal, state)
    with pytest.raises(ValueError, match="another cluster"):
        recover(cluster, journal)


def test_rollback_attempts_all_deployments_and_reports_failures() -> None:
    cluster = StagingCluster("kind-acceptance")
    cluster.run = Mock(side_effect=[subprocess.CalledProcessError(1, "undo"), "", ""])  # type: ignore[method-assign]
    with pytest.raises(RuntimeError, match="Rollback incomplete"):
        cluster.rollback({"gateway": "3", "tool-gateway": "2"})
    assert cluster.run.call_count == 3


def test_failed_network_gate_prevents_schedule_promotion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import scripts.deploy_staging_release as staging

    (tmp_path / "deployments.txt").write_text("gateway\ntool-gateway\n", encoding="utf-8")
    cluster = cluster_mock()
    monkeypatch.setattr(staging, "live_probe", lambda *_args: {"passed": False})
    with pytest.raises(RuntimeError, match="NetworkPolicy enforcement failed"):
        deploy(cluster, tmp_path, "education")
    assert all(call.args[0].name != "schedules.yaml" for call in cluster.apply.call_args_list)
    cluster.rollback.assert_called_once()


def test_schedule_activation_refuses_recovered_release(tmp_path: Path) -> None:
    cluster = cluster_mock()
    journal = tmp_path / "state.json"
    write_state(journal, {"context": cluster.context, "namespace": "idea-validator",
                          "mutation_started": True, "recovered": True})
    with pytest.raises(ValueError, match="active release"):
        activate_schedules(cluster, journal)
    cluster.run.assert_not_called()
