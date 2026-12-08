"""Verify the repository's static Docker image contracts without claiming live builds."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parents[1]
SERVICES = (
    "gateway", "profile", "collection", "retrieval", "guardrails", "agents",
    "orchestration", "scoring", "verdict", "agentops", "tool-gateway",
)
PINNED_BASE = re.compile(r"^FROM\s+\S+@sha256:[0-9a-f]{64}(?:\s+AS\s+\S+)?$", re.MULTILINE)


def verify_docker(
    *,
    root: Path = ROOT,
    workflow_path: Path | None = None,
    jenkinsfile_path: Path | None = None,
) -> dict[str, Any]:
    workflow = (workflow_path or root / ".github" / "workflows" / "quality.yml").read_text(
        encoding="utf-8"
    )
    jenkinsfile = (jenkinsfile_path or root / "Jenkinsfile").read_text(encoding="utf-8")
    compose = yaml.safe_load((root / "docker-compose.yml").read_text(encoding="utf-8"))
    dockerfiles = {service: root / "services" / service / "Dockerfile" for service in SERVICES}

    checks: dict[str, bool] = {
        "all_application_dockerfiles": all(path.is_file() for path in dockerfiles.values()),
        "dockerignore_present": (root / ".dockerignore").is_file(),
        "requirements_pinned": _requirements_are_pinned(root / "requirements.txt"),
        "workflow_uses_commit_sha_tags": (
            "--tag idea-validator-${{ matrix.service }}:${{ github.sha }} ." in workflow
            and "image-ref: idea-validator-${{ matrix.service }}:${{ github.sha }}" in workflow
        ),
        "jenkins_uses_commit_sha_tags": _jenkins_uses_commit_sha_tags(jenkinsfile),
        "workflow_scan_fails_closed": 'exit-code: "1"' in workflow,
        "jenkins_scan_fails_closed": "--exit-code 1" in jenkinsfile,
        "compose_configurable_gateway_bind": (
            "GATEWAY_BIND_ADDRESS" in (root / "docker-compose.yml").read_text(encoding="utf-8")
        ),
        "compose_healthchecks": _compose_healthchecks(compose),
    }
    for service, path in dockerfiles.items():
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        checks[f"{service}_multi_stage"] = "AS build" in text and text.count("FROM ") >= 2
        checks[f"{service}_pinned_base"] = len(PINNED_BASE.findall(text)) >= 2
        checks[f"{service}_non_root_runtime"] = "USER app" in text
        checks[f"{service}_configurable_bind"] = '"--host", "0.0.0.0"' in text
        checks[f"{service}_no_latest_tag"] = ":latest" not in text
        checks[f"{service}_security_refresh"] = (
            "ARG SECURITY_REFRESH=" in text and 'test -n "$SECURITY_REFRESH"' in text
        )

    missing = sorted(name for name, passed in checks.items() if not passed)
    return {
        "mode": "structural",
        "live_images_verified": False,
        "services": list(SERVICES),
        "checks": checks,
        "missing_checks": missing,
        "passed": not missing,
    }


def _requirements_are_pinned(path: Path) -> bool:
    if not path.is_file():
        return False
    requirements = [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    return bool(requirements) and all("==" in line for line in requirements)


def _jenkins_uses_commit_sha_tags(jenkinsfile: str) -> bool:
    return (
        "git rev-parse --verify HEAD" in jenkinsfile
        and "Jenkins requires a full commit SHA" in jenkinsfile
        and "${RELEASE_REGISTRY}/${service}:${IMAGE_TAG}" in jenkinsfile
        and "env.IMAGE_TAG = commitSha" in jenkinsfile
    )


def _compose_healthchecks(compose: Any) -> bool:
    services = compose.get("services", {}) if isinstance(compose, dict) else {}
    return all(
        isinstance(services.get(service, {}).get("healthcheck"), dict) for service in SERVICES
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = verify_docker()
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return int(not report["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
