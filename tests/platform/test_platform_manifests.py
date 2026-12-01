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

    assert {"gateway", "profile", "collection", "retrieval", "guardrails", "agents"} <= set(
        services
    )
    assert {"postgres", "redis"} <= set(services)


def test_kubernetes_manifests_have_workload_probes_and_default_deny() -> None:
    documents: list[dict[str, object]] = []
    for path in (ROOT / "k8s").glob("*.yaml"):
        documents.extend(load_documents(path))

    kinds = {document.get("kind") for document in documents}
    assert {"Namespace", "ConfigMap", "Secret", "Deployment", "StatefulSet", "Service"} <= kinds
    policies = [document for document in documents if document.get("kind") == "NetworkPolicy"]
    assert any(document["metadata"]["name"] == "default-deny-egress" for document in policies)

    deployments = [document for document in documents if document.get("kind") == "Deployment"]
    app_deployments = [
        deployment for deployment in deployments if deployment["metadata"]["name"] != "redis"
    ]
    assert len(app_deployments) == 6
    for deployment in app_deployments:
        container = deployment["spec"]["template"]["spec"]["containers"][0]
        assert "readinessProbe" in container
        assert "livenessProbe" in container
        assert "resources" in container


def test_ci_and_jenkins_fail_closed_before_promotion() -> None:
    workflow = (ROOT / ".github" / "workflows" / "quality.yml").read_text(encoding="utf-8")
    jenkinsfile = (ROOT / "Jenkinsfile").read_text(encoding="utf-8")

    assert "aquasecurity/trivy-action@v0.36.0" in workflow
    assert 'exit-code: "1"' in workflow
    assert "cron('H 2 * * *')" in jenkinsfile
    assert "kubectl -n idea-validator rollout undo deployment/gateway" in jenkinsfile
    assert "PUSH_IMAGES" in jenkinsfile
