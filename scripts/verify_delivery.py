"""Verify CI/CD delivery contracts without claiming live pipeline execution."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_WORKFLOW = ROOT / ".github" / "workflows" / "quality.yml"
DEFAULT_JENKINSFILE = ROOT / "Jenkinsfile"
DEFAULT_RULESET = ROOT / ".github" / "rulesets" / "main.json"
DEFAULT_STAGING_SCRIPT = ROOT / "scripts" / "deploy_staging_release.py"
REQUIRED_FRONTEND_COMMANDS = ("npm ci", "npm run check:web", "npm audit --audit-level=low")
INTEGRATION_AND_RELEASE_BRANCHES = {"dev", "main"}
REQUIRED_SERVICES = {
    "gateway", "profile", "collection", "retrieval", "guardrails", "agents",
    "orchestration", "scoring", "verdict", "agentops", "tool-gateway",
}


def verify_delivery(
    workflow_path: Path = DEFAULT_WORKFLOW,
    jenkinsfile_path: Path = DEFAULT_JENKINSFILE,
    ruleset_path: Path = DEFAULT_RULESET,
    staging_path: Path = DEFAULT_STAGING_SCRIPT,
) -> dict[str, Any]:
    workflow_text = workflow_path.read_text(encoding="utf-8")
    workflow = yaml.safe_load(workflow_text)
    jenkinsfile = jenkinsfile_path.read_text(encoding="utf-8")
    ruleset = json.loads(ruleset_path.read_text(encoding="utf-8"))
    staging = staging_path.read_text(encoding="utf-8")
    # PyYAML interprets the unquoted GitHub Actions key `on` as a YAML 1.1 boolean.
    triggers = workflow.get("on", workflow.get(True, {}))
    pr_events = (triggers.get("pull_request") or {}).get("types", [])
    push_branches = triggers.get("push", {}).get("branches", [])
    checks = {
        "pull_request_trigger": {"opened", "synchronize", "reopened", "edited"} <= set(pr_events),
        "main_and_dev_push_trigger": INTEGRATION_AND_RELEASE_BRANCHES <= set(push_branches),
        "python_quality_job": _has_job(workflow, "python-quality"),
        "python_quality_commands": _contains_all(
            workflow_text,
            (
                "python -m ruff check .",
                "python -m mypy schemas services scripts",
                "python -m pytest -q",
                "python -m scripts.export_schemas",
                "python scripts/verify_docs.py",
                "python scripts/verify_docker.py",
                "python scripts/verify_scheduled_evaluation.py",
                "python scripts/verify_cluster.py --manifest-only",
                "python -m scripts.evaluate_retrieval",
            ),
        ),
        "frontend_quality_commands": _frontend_gate_is_complete(workflow),
        "verdict_engine_gate": "python -m pytest -q tests/verdict" in workflow_text,
        "scheduled_evaluation_contract": (
            "python scripts/verify_scheduled_evaluation.py" in workflow_text
        ),
        "retrieval_report_is_archived": "ci-artifacts/retrieval.json" in workflow_text,
        "failure_evidence_is_uploaded": (
            "actions/upload-artifact@v4.6.2" in workflow_text
            and "if: always()" in workflow_text
        ),
        "runtime_integration_smoke": _has_job(workflow, "runtime-integration")
        and "python -m scripts.smoke_core --base-url http://127.0.0.1:8000" in workflow_text,
        "runtime_replica_smoke": _has_job(workflow, "runtime-replicas")
        and "--replica-url http://127.0.0.1:8001" in workflow_text,
        "main_and_dev_ruleset_scope": _ruleset_protects_both_branches(ruleset),
        "main_and_dev_require_quality_checks": _required_status_checks_are_complete(ruleset),
        "application_image_matrix": _service_matrix_is_complete(workflow),
        "trivy_action_present": "aquasecurity/trivy-action@v0.36.0" in workflow_text,
        "trivy_fails_closed": 'exit-code: "1"' in workflow_text,
        "jenkins_validate": _stage_present(jenkinsfile, "Validate"),
        "jenkins_build": _stage_present(jenkinsfile, "Build"),
        "jenkins_scan": _stage_present(jenkinsfile, "Scan") and "trivy image" in jenkinsfile,
        "jenkins_push_is_gated": "PUSH_IMAGES" in jenkinsfile and "withCredentials" in jenkinsfile,
        "jenkins_deploy": _stage_present(jenkinsfile, "Deploy and smoke")
        and _contains_all(jenkinsfile, (
            "!params.PUSH_IMAGES", "scripts.render_staging_release",
            "scripts.deploy_staging_release", '"$IV_STAGING_CONTEXT"',
        ))
        and (
            "git rev-parse HEAD" in jenkinsfile
            or "git rev-parse --verify HEAD" in jenkinsfile
        )
        and _contains_all(staging, ('"deployments.yaml"', '"schedules.yaml"')),
        "jenkins_smoke": _contains_all(staging, (
            'with_name("smoke_core.py")', '"deployment/gateway"',
        )),
        "jenkins_nightly": _stage_present(jenkinsfile, "Nightly evaluation")
        and "TimerTrigger" in jenkinsfile
        and "archiveArtifacts" in jenkinsfile,
        "jenkins_rollback": '"rollout", "undo", resource' in staging
        and '--rollback --state' in jenkinsfile,
        "jenkins_requires_commit_sha": (
            "git rev-parse --verify HEAD" in jenkinsfile
            and "Jenkins requires a full commit SHA" in jenkinsfile
            and "env.IMAGE_TAG = commitSha" in jenkinsfile
            and not re.search(r"(?m)^\s*IMAGE_TAG\s*=", jenkinsfile)
        ),
        "jenkins_deploys_commit_sha_images": (
            'scripts.render_staging_release --registry "$RELEASE_REGISTRY" --commit "$IMAGE_TAG"'
            in jenkinsfile
            and 'cluster.apply(release / "deployments.yaml")' in staging
        ),
        "jenkins_network_policy_live_probe": (
            "python scripts/verify_network_policy.py --live" in jenkinsfile
            and "ci-artifacts/network-policy-live.json" in jenkinsfile
        ),
        "jenkins_cluster_live_evidence": (
            _stage_present(jenkinsfile, "Runtime verification")
            and "python scripts/verify_cluster.py --namespace idea-validator" in jenkinsfile
            and "ci-artifacts/cluster-live.json" in jenkinsfile
        ),
        "jenkins_rollout_live_evidence": (
            _stage_present(jenkinsfile, "Runtime verification")
            and (
                "python scripts/verify_rollout_policy.py --live --namespace idea-validator"
                in jenkinsfile
            )
            and "ci-artifacts/rollout-live.json" in jenkinsfile
        ),
        "jenkins_controlled_rollback_evidence": (
            "name: 'EXERCISE_ROLLBACK'" in jenkinsfile
            and _stage_present(jenkinsfile, "Rollback verification")
            and "--exercise-rollback" in jenkinsfile
            and "ci-artifacts/rollback-live.json" in jenkinsfile
        ),
        "jenkins_hpa_observation_evidence": (
            "name: 'OBSERVE_HPA'" in jenkinsfile
            and _stage_present(jenkinsfile, "HPA observation")
            and "--observe-hpa" in jenkinsfile
            and "ci-artifacts/hpa-live.json" in jenkinsfile
        ),
        "jenkins_archives_evidence": "archiveArtifacts artifacts: 'ci-artifacts/**'" in jenkinsfile,
        "jenkins_clears_previous_evidence": (
            re.search(r"dir\('ci-artifacts'\)\s*\{\s*deleteDir\(\)\s*\}", jenkinsfile) is not None
            and _ordered(jenkinsfile, "deleteDir()", "mkdir -p ci-artifacts")
        ),
        "jenkins_failure_mode_parameter": "name: 'FAILURE_MODE'" in jenkinsfile,
        "jenkins_scan_failure_stops_push": _ordered(
            jenkinsfile,
            "Controlled scan failure: promotion must stop before registry push",
            "stage('Push')",
        ),
        "jenkins_deploy_failure_rolls_back": (
            "Controlled deployment failure: staging promotion must roll back" in staging
            and "recover(cluster, state_path)" in staging
        ),
        "jenkins_smoke_failure_rolls_back": (
            "Controlled smoke failure: staging promotion must roll back" in staging
            and "recover(cluster, state_path)" in staging
        ),
        "jenkins_nightly_contract": (
            (
                "python -m scripts.evaluate_retrieval --input "
                '\"${CORPUS_SNAPSHOT}\" --report ci-artifacts/nightly-retrieval.json'
            ) in jenkinsfile
            and "python scripts/verify_scheduled_evaluation.py > "
            "ci-artifacts/nightly-schedule-contract.json"
            in jenkinsfile
        ),
        "jenkins_rollback_is_deployment_scoped": (
            "env.DEPLOYMENT_STARTED = 'false'" in jenkinsfile
            and not re.search(r"(?m)^\s*DEPLOYMENT_STARTED\s*=", jenkinsfile)
            and "env.DEPLOYMENT_STARTED = 'true'" in jenkinsfile
            and '".staging-state/$BUILD_NUMBER.json"' in jenkinsfile
            and "env.DEPLOYMENT_STARTED == 'true'" in jenkinsfile
            and 'state.get("mutation_started")' in staging
        ),
        "jenkins_requires_explicit_context": (
            '${IV_STAGING_CONTEXT:?Configure the explicit staging context}' in jenkinsfile
            and 'kubectl apply -f k8s/' not in jenkinsfile
            and '--live --context "$IV_STAGING_CONTEXT"' in jenkinsfile
            and '--namespace idea-validator --context "$IV_STAGING_CONTEXT"' in jenkinsfile
        ),
        "jenkins_nightly_blocks_promotion": _ordered(
            jenkinsfile, "stage('Nightly evaluation')", "stage('Build')"
        ) and 'scripts.audit_corpus "$CORPUS_SNAPSHOT"' in jenkinsfile,
        "jenkins_scan_reports_archived": '--output "ci-artifacts/trivy-${service}.json"'
        in jenkinsfile,
        "jenkins_recovery_journal_not_archived": (
            "archiveArtifacts artifacts: 'ci-artifacts/**'" in jenkinsfile
            and "archiveArtifacts artifacts: '**'" not in jenkinsfile
        ),
        "jenkins_schedules_activate_after_gates": (
            "--suspend-schedules" in jenkinsfile
            and "--activate-schedules" in jenkinsfile
            and _ordered(jenkinsfile, "stage('Smoke')", "stage('Activate schedules')")
        ),
    }
    missing = sorted(name for name, passed in checks.items() if not passed)
    return {
        "mode": "structural",
        "live_runs_verified": False,
        "workflow": _display_path(workflow_path),
        "jenkinsfile": _display_path(jenkinsfile_path),
        "checks": checks,
        "missing_checks": missing,
        "passed": not missing,
    }


def _has_job(workflow: Any, name: str) -> bool:
    return (
        isinstance(workflow, dict)
        and isinstance(workflow.get("jobs"), dict)
        and name in workflow["jobs"]
    )


def _display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def _service_matrix_is_complete(workflow: Any) -> bool:
    if not _has_job(workflow, "container-build-and-scan"):
        return False
    job = workflow["jobs"]["container-build-and-scan"]
    services = job.get("strategy", {}).get("matrix", {}).get("service", [])
    return set(services) == REQUIRED_SERVICES


def _frontend_gate_is_complete(workflow: Any) -> bool:
    if not _has_job(workflow, "frontend-quality"):
        return False
    job = workflow["jobs"]["frontend-quality"]
    if "if" in job or job.get("continue-on-error", False):
        return False
    steps = job.get("steps", [])
    commands = tuple(step["run"] for step in steps if "run" in step)
    if not all(any(command in run for run in commands) for command in REQUIRED_FRONTEND_COMMANDS):
        return False
    return all(
        not step.get("continue-on-error", False)
        for step in steps
        if "run" in step
    )


def _required_status_checks_are_complete(ruleset: dict[str, Any]) -> bool:
    expected = {"python-quality", "frontend-quality", "runtime-integration", "runtime-replicas"} | {
        f"container-build-and-scan ({service})" for service in REQUIRED_SERVICES
    }
    for rule in ruleset.get("rules", []):
        if rule.get("type") == "required_status_checks":
            params = rule.get("parameters", {})
            contexts = {check["context"] for check in params.get("required_status_checks", [])}
            strict = params.get("strict_required_status_checks_policy") is True
            return expected <= contexts and strict
    return False


def _ruleset_protects_both_branches(ruleset: dict[str, Any]) -> bool:
    refs = ruleset.get("conditions", {}).get("ref_name", {})
    expected = {f"refs/heads/{branch}" for branch in INTEGRATION_AND_RELEASE_BRANCHES}
    return (
        ruleset.get("target") == "branch"
        and ruleset.get("enforcement") == "active"
        and set(refs.get("include", [])) == expected
        and refs.get("exclude") == []
        and ruleset.get("bypass_actors") == []
    )


def _contains_all(text: str, fragments: tuple[str, ...]) -> bool:
    return all(fragment in text for fragment in fragments)


def _ordered(text: str, first: str, second: str) -> bool:
    try:
        return text.index(first) < text.index(second)
    except ValueError:
        return False


def _stage_present(jenkinsfile: str, stage: str) -> bool:
    return re.search(rf"stage\(['\"]{re.escape(stage)}['\"]\)", jenkinsfile) is not None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workflow", type=Path, default=DEFAULT_WORKFLOW)
    parser.add_argument("--jenkinsfile", type=Path, default=DEFAULT_JENKINSFILE)
    parser.add_argument("--ruleset", type=Path, default=DEFAULT_RULESET)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = verify_delivery(args.workflow, args.jenkinsfile, args.ruleset)
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return int(not report["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
