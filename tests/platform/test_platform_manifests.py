from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_documents(path: Path) -> list[dict[str, object]]:
    documents = list(yaml.safe_load_all(path.read_text(encoding="utf-8")))
    return [document for document in documents if document]


def test_compose_declares_all_runtime_services() -> None:
    compose = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    services = compose["services"]

    assert {
        "gateway", "profile", "collection", "retrieval", "guardrails", "agents",
        "orchestration", "scoring", "verdict", "agentops", "tool-gateway",
    } <= set(services)
    assert {"postgres", "redis"} <= set(services)
    assert {
        name for name, service in services.items()
        if service.get("ports") and not service.get("profiles")
    } == {"gateway"}
    assert services["jenkins"]["profiles"] == ["jenkins"]
    assert all(port.startswith("127.0.0.1:") for port in services["jenkins"]["ports"])
    assert services["collection"]["environment"]["M5_SERVICE_URL"] == "http://tool-gateway:8000"


def test_kubernetes_manifests_have_workload_probes_and_default_deny() -> None:
    documents: list[dict[str, object]] = []
    for path in (ROOT / "k8s").glob("*.yaml"):
        documents.extend(load_documents(path))

    kinds = {document.get("kind") for document in documents}
    assert {
        "Namespace",
        "ConfigMap",
        "Secret",
        "Deployment",
        "StatefulSet",
        "Service",
        "PersistentVolumeClaim",
        "CronJob",
    } <= kinds
    policies = [document for document in documents if document.get("kind") == "NetworkPolicy"]
    assert any(document["metadata"]["name"] == "default-deny-egress" for document in policies)

    deployments = [document for document in documents if document.get("kind") == "Deployment"]
    app_deployments = [
        deployment for deployment in deployments if deployment["metadata"]["name"] != "redis"
    ]
    assert {deployment["metadata"]["name"] for deployment in app_deployments} == {
        "gateway", "profile", "collection", "retrieval", "guardrails", "agents",
        "orchestration", "scoring", "verdict", "agentops", "tool-gateway",
    }
    for deployment in app_deployments:
        container = deployment["spec"]["template"]["spec"]["containers"][0]
        assert "readinessProbe" in container
        assert container["startupProbe"]["httpGet"]["path"] == "/health"
        assert "livenessProbe" in container
        assert "resources" in container
        assert deployment["spec"]["strategy"]["type"] == "RollingUpdate"
        assert deployment["spec"]["revisionHistoryLimit"] == 3

    hpas = [
        document for document in documents if document.get("kind") == "HorizontalPodAutoscaler"
    ]
    assert any(document["metadata"]["name"] == "gateway" for document in hpas)
    jobs = {
        document["metadata"]["name"]
        for document in documents
        if document.get("kind") == "CronJob"
    }
    assert {"collection-refresh", "retrieval-evaluation"} <= jobs


def test_ci_and_jenkins_fail_closed_before_promotion() -> None:
    workflow = (ROOT / ".github" / "workflows" / "quality.yml").read_text(encoding="utf-8")
    jenkinsfile = (ROOT / "Jenkinsfile").read_text(encoding="utf-8")

    assert "aquasecurity/trivy-action@v0.36.0" in workflow
    assert 'exit-code: "1"' in workflow
    assert "cron('H 2 * * *')" in jenkinsfile
    assert "--rollback --state" in jenkinsfile
    assert "python scripts/verify_network_policy.py --live" in jenkinsfile
    assert "python scripts/verify_cluster.py --namespace idea-validator" in jenkinsfile
    assert (
        "python scripts/verify_rollout_policy.py --live --namespace idea-validator"
        in jenkinsfile
    )
    assert "name: 'EXERCISE_ROLLBACK'" in jenkinsfile
    assert "--exercise-rollback" in jenkinsfile
    assert "name: 'OBSERVE_HPA'" in jenkinsfile
    assert "--observe-hpa" in jenkinsfile
    assert "!params.PUSH_IMAGES" in jenkinsfile
    assert "scripts.deploy_staging_release" in jenkinsfile
    assert "PUSH_IMAGES" in jenkinsfile
    assert "python -m pytest -q tests/verdict" in workflow
    assert "actions/upload-artifact@v4.6.2" in workflow
    assert "git rev-parse --verify HEAD" in jenkinsfile
    assert "archiveArtifacts artifacts: 'ci-artifacts/**'" in jenkinsfile
    assert (
        'scripts.render_staging_release --registry "$RELEASE_REGISTRY" --commit "$IMAGE_TAG"'
        in jenkinsfile
    )
    assert "DEPLOYMENTS" in jenkinsfile
    assert "tool-gateway" in jenkinsfile
    assert "name: 'FAILURE_MODE'" in jenkinsfile
    assert "Controlled scan failure: promotion must stop before registry push" in jenkinsfile
    staging = (ROOT / "scripts" / "deploy_staging_release.py").read_text(encoding="utf-8")
    assert "Controlled deployment failure: staging promotion must roll back" in staging
    assert "Controlled smoke failure: staging promotion must roll back" in staging
    assert '"rollout", "undo", resource' in staging
    assert ".staging-state/$BUILD_NUMBER.json" in jenkinsfile
    assert "env.DEPLOYMENT_STARTED == 'true'" in jenkinsfile


def test_cluster_evidence_script_manifest_mode() -> None:
    import subprocess
    import sys

    result = subprocess.run(
        [sys.executable, "scripts/verify_cluster.py", "--manifest-only"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert '"gateway_hpa_present": true' in result.stdout
    assert '"rolling_update_complete": true' in result.stdout
    assert '"scheduled_jobs_present": true' in result.stdout


def test_delivery_contract_verifier_passes_structural_checks() -> None:
    import scripts.verify_delivery as delivery

    report = delivery.verify_delivery()

    assert report["mode"] == "structural"
    assert report["live_runs_verified"] is False
    assert report["passed"] is True
    assert report["missing_checks"] == []


def test_delivery_contract_verifier_rejects_skippable_frontend_gate(tmp_path: Path) -> None:
    import scripts.verify_delivery as delivery

    workflow = delivery.DEFAULT_WORKFLOW.read_text(encoding="utf-8").replace(
        "run: npm audit --audit-level=low",
        "continue-on-error: true\n        run: npm audit --audit-level=low",
    )
    altered = tmp_path / "quality.yml"
    altered.write_text(workflow, encoding="utf-8")
    report = delivery.verify_delivery(workflow_path=altered)

    assert report["passed"] is False
    assert "frontend_quality_commands" in report["missing_checks"]


def test_delivery_contract_requires_verdict_and_failure_evidence(tmp_path: Path) -> None:
    import scripts.verify_delivery as delivery

    workflow = delivery.DEFAULT_WORKFLOW.read_text(encoding="utf-8")
    altered = tmp_path / "quality.yml"
    altered.write_text(
        workflow.replace("python -m pytest -q tests/verdict", "python -m pytest -q tests/all"),
        encoding="utf-8",
    )

    report = delivery.verify_delivery(workflow_path=altered)

    assert report["passed"] is False
    assert "verdict_engine_gate" in report["missing_checks"]


def test_delivery_contract_requires_controlled_failure_modes(tmp_path: Path) -> None:
    import scripts.verify_delivery as delivery

    jenkinsfile = delivery.DEFAULT_JENKINSFILE.read_text(encoding="utf-8")
    altered = tmp_path / "Jenkinsfile"
    altered.write_text(
        jenkinsfile.replace("name: 'FAILURE_MODE'", "name: 'TEST_MODE'"),
        encoding="utf-8",
    )

    report = delivery.verify_delivery(jenkinsfile_path=altered)

    assert report["passed"] is False
    assert "jenkins_failure_mode_parameter" in report["missing_checks"]


def test_delivery_contract_requires_dev_ci_and_protection_scope(tmp_path: Path) -> None:
    import scripts.verify_delivery as delivery

    workflow = delivery.DEFAULT_WORKFLOW.read_text(encoding="utf-8")
    ruleset = delivery.DEFAULT_RULESET.read_text(encoding="utf-8")
    workflow_copy = tmp_path / "quality.yml"
    ruleset_copy = tmp_path / "main.json"
    workflow_copy.write_text(workflow.replace("[dev, main]", "[main]"), encoding="utf-8")
    ruleset_copy.write_text(ruleset.replace(', "refs/heads/dev"', ""), encoding="utf-8")

    report = delivery.verify_delivery(workflow_path=workflow_copy, ruleset_path=ruleset_copy)

    assert report["passed"] is False
    assert "main_and_dev_push_trigger" in report["missing_checks"]
    assert "main_and_dev_ruleset_scope" in report["missing_checks"]


def test_network_policy_verifier_limits_wide_egress_to_m5() -> None:
    import scripts.verify_network_policy as network_policy

    report = network_policy.verify_network_policy(network_policy.load_policies())

    assert report["mode"] == "manifest-only"
    assert report["live_cni_enforcement_verified"] is False
    assert report["passed"] is True
    assert report["missing_checks"] == []


def test_network_policy_live_verifier_fails_closed_without_kubectl() -> None:
    import scripts.verify_network_policy as network_policy

    report = network_policy.verify_live_network_policy(kubectl="kubectl-that-does-not-exist")

    assert report["cluster_ready"] is False
    assert report["live_cni_enforcement_verified"] is False
    assert report["passed"] is False


def test_rollout_policy_verifier_bounds_hpa_and_rolling_updates() -> None:
    import scripts.verify_rollout_policy as rollout_policy

    report = rollout_policy.verify_rollout_policy(rollout_policy.load_manifests())

    assert report["mode"] == "manifest-only"
    assert report["live_metrics_server_verified"] is False
    assert report["live_rollout_rollback_verified"] is False
    assert report["passed"] is True
    assert report["missing_checks"] == []
