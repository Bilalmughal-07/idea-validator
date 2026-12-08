from __future__ import annotations

from pathlib import Path

import scripts.verify_docker as docker_contract

ROOT = Path(__file__).resolve().parents[2]


def test_docker_contract_covers_all_services_and_sha_tags() -> None:
    report = docker_contract.verify_docker(root=ROOT)

    assert report["passed"] is True
    assert report["live_images_verified"] is False
    assert set(report["services"]) == {
        "gateway",
        "profile",
        "collection",
        "retrieval",
        "guardrails",
        "agents",
        "orchestration", "scoring", "verdict", "agentops", "tool-gateway",
    }
    assert report["missing_checks"] == []


def test_docker_contract_rejects_ci_only_image_tags(tmp_path: Path) -> None:
    workflow = ROOT / ".github" / "workflows" / "quality.yml"
    altered = tmp_path / "quality.yml"
    altered.write_text(
        workflow.read_text(encoding="utf-8").replace("${{ github.sha }}", "ci"),
        encoding="utf-8",
    )

    report = docker_contract.verify_docker(root=ROOT, workflow_path=altered)

    assert report["passed"] is False
    assert "workflow_uses_commit_sha_tags" in report["missing_checks"]
