"""Verify the manifest-level HPA and rollout policy contract."""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any
from uuid import uuid4

import yaml  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST_DIR = ROOT / "k8s"
DEFAULT_OUTPUT = ROOT / "docs" / "evidence" / "ROLLOUT_POLICY_2026-12-01.json"
APPLICATIONS = {
    "gateway", "profile", "collection", "retrieval", "guardrails", "agents",
    "orchestration", "scoring", "verdict", "agentops", "tool-gateway",
}
EXPECTED_SCALE_BEHAVIOR = {
    "scaleUp": {
        "stabilizationWindowSeconds": 0,
        "policies": [{"type": "Percent", "value": 100, "periodSeconds": 60}],
    },
    "scaleDown": {
        "stabilizationWindowSeconds": 300,
        "policies": [{"type": "Percent", "value": 25, "periodSeconds": 60}],
    },
}


def load_manifests(manifest_dir: Path = DEFAULT_MANIFEST_DIR) -> list[dict[str, Any]]:
    documents: list[dict[str, Any]] = []
    for path in sorted(manifest_dir.glob("*.yaml")):
        for document in yaml.safe_load_all(path.read_text(encoding="utf-8")):
            if isinstance(document, dict):
                documents.append(document)
    return documents


def verify_rollout_policy(documents: Iterable[dict[str, Any]]) -> dict[str, Any]:
    manifest_list = list(documents)
    deployments = {
        str(document.get("metadata", {}).get("name", "")): document
        for document in manifest_list
        if document.get("kind") == "Deployment"
    }
    hpas = {
        str(document.get("metadata", {}).get("name", "")): document
        for document in manifest_list
        if document.get("kind") == "HorizontalPodAutoscaler"
    }
    gateway_hpa = hpas.get("gateway", {})
    checks = {
        "gateway_hpa_present": _gateway_hpa_target_is_gateway(gateway_hpa),
        "hpa_bounds_valid": _hpa_bounds_are_valid(gateway_hpa),
        "hpa_cpu_target_valid": _hpa_cpu_target(gateway_hpa) == 70,
        "hpa_scale_behavior_bounded": gateway_hpa.get("spec", {}).get("behavior")
        == EXPECTED_SCALE_BEHAVIOR,
        "application_deployments_complete": APPLICATIONS <= set(deployments),
        "rolling_update_strategy_valid": all(
            _rolling_update_is_valid(deployments.get(name, {})) for name in APPLICATIONS
        ),
        "selector_template_alignment": all(
            _selector_matches_template(deployments.get(name, {})) for name in APPLICATIONS
        ),
        "probes_and_resources_complete": all(
            _probes_and_resources_present(deployments.get(name, {}))
            for name in APPLICATIONS
        ),
    }
    missing = sorted(name for name, passed in checks.items() if not passed)
    return {
        "mode": "manifest-only",
        "live_metrics_server_verified": False,
        "live_rollout_rollback_verified": False,
        "deployment_names": sorted(deployments),
        "hpa_names": sorted(hpas),
        "checks": checks,
        "missing_checks": missing,
        "passed": not missing,
    }


def verify_live_rollout(
    *,
    namespace: str = "idea-validator",
    exercise_rollback: bool = False,
    observe_hpa: bool = False,
    observation_seconds: int = 30,
    require_scale_out: bool = False,
    timeout_seconds: int = 180,
) -> dict[str, Any]:
    """Check HPA/rollout state and optionally exercise a controlled rollback."""

    hpa = _run_kubectl(
        ["-n", namespace, "get", "hpa", "gateway", "-o", "json"],
        timeout_seconds=timeout_seconds,
    )
    gateway = _run_kubectl(
        [
            "-n",
            namespace,
            "rollout",
            "status",
            "deployment/gateway",
            "--timeout=180s",
        ],
        timeout_seconds=timeout_seconds,
    )
    checks: dict[str, bool] = {
        "hpa_status_available": _hpa_status_available(hpa),
        "gateway_rollout_healthy": gateway["returncode"] == 0,
    }
    evidence: dict[str, Any] = {"hpa": hpa, "gateway_rollout": gateway}
    if observe_hpa:
        observation = _observe_hpa(
            namespace=namespace,
            initial=hpa,
            observation_seconds=observation_seconds,
            timeout_seconds=timeout_seconds,
        )
        evidence["hpa_observation"] = observation
        checks["hpa_observation_available"] = observation["passed"]
        if require_scale_out:
            checks["hpa_scale_out_observed"] = observation["scale_out_observed"]
    if exercise_rollback and gateway["returncode"] == 0:
        bad_image = f"idea-validator-gateway:rollback-probe-{uuid4().hex[:8]}"
        set_bad = _run_kubectl(
            [
                "-n",
                namespace,
                "set",
                "image",
                "deployment/gateway",
                f"gateway={bad_image}",
            ],
            timeout_seconds=timeout_seconds,
        )
        failed_rollout = _run_kubectl(
            [
                "-n",
                namespace,
                "rollout",
                "status",
                "deployment/gateway",
                # Keep the negative probe bounded so CI agents do not spend a full
                # rollout window waiting on an image that is intentionally absent.
                "--timeout=15s",
            ],
            timeout_seconds=timeout_seconds,
        )
        rollback = _run_kubectl(
            ["-n", namespace, "rollout", "undo", "deployment/gateway"],
            timeout_seconds=timeout_seconds,
        )
        recovered = _run_kubectl(
            [
                "-n",
                namespace,
                "rollout",
                "status",
                "deployment/gateway",
                "--timeout=180s",
            ],
            timeout_seconds=timeout_seconds,
        )
        smoke = _run_kubectl(
            [
                "-n",
                namespace,
                "run",
                f"rollout-smoke-{uuid4().hex[:8]}",
                "--rm",
                "--attach",
                "--restart=Never",
                "--image=curlimages/curl:8.11.1",
                "--command",
                "--",
                "curl",
                "-fsS",
                "--max-time",
                "10",
                "http://gateway:8000/health",
            ],
            timeout_seconds=timeout_seconds,
        )
        checks.update(
            {
                "bad_rollout_rejected": set_bad["returncode"] == 0
                and failed_rollout["returncode"] != 0,
                "rollback_command_succeeded": rollback["returncode"] == 0,
                "rollback_recovered": recovered["returncode"] == 0,
                "post_rollback_smoke_passed": smoke["returncode"] == 0,
            }
        )
        evidence.update(
            {
                "bad_image": bad_image,
                "set_bad_image": set_bad,
                "failed_rollout": failed_rollout,
                "rollback": rollback,
                "recovered_rollout": recovered,
                "post_rollback_smoke": smoke,
            }
        )
    return {
        "mode": "live",
        "namespace": namespace,
        "exercise_rollback": exercise_rollback,
        "observe_hpa": observe_hpa,
        "require_scale_out": require_scale_out,
        "live_metrics_server_verified": checks["hpa_status_available"],
        "live_rollout_rollback_verified": exercise_rollback
        and all(
            checks.get(name, False)
            for name in (
                "bad_rollout_rejected",
                "rollback_command_succeeded",
                "rollback_recovered",
                "post_rollback_smoke_passed",
            )
        ),
        "checks": checks,
        "evidence": evidence,
        "passed": all(checks.values()),
    }


def _observe_hpa(
    *,
    namespace: str,
    initial: dict[str, Any],
    observation_seconds: int,
    timeout_seconds: int,
) -> dict[str, Any]:
    """Poll HPA status for bounded evidence without mutating the workload."""

    initial_snapshot = _hpa_snapshot(initial)
    samples = [initial_snapshot] if initial_snapshot else []
    deadline = time.monotonic() + observation_seconds
    while time.monotonic() < deadline:
        time.sleep(min(5, max(0, deadline - time.monotonic())))
        result = _run_kubectl(
            ["-n", namespace, "get", "hpa", "gateway", "-o", "json"],
            timeout_seconds=timeout_seconds,
        )
        snapshot = _hpa_snapshot(result)
        if snapshot:
            samples.append(snapshot)
    baseline = initial_snapshot.get("current_replicas") if initial_snapshot else None
    scale_out_observed = bool(
        isinstance(baseline, int)
        and any(
            sample.get("current_replicas", 0) > baseline
            or sample.get("desired_replicas", 0) > baseline
            for sample in samples
        )
    )
    return {
        "observation_seconds": observation_seconds,
        "sample_count": len(samples),
        "samples": samples,
        "scale_out_observed": scale_out_observed,
        "passed": bool(samples),
    }


def _hpa_snapshot(result: dict[str, Any]) -> dict[str, Any] | None:
    if result.get("returncode") != 0:
        return None
    try:
        body = json.loads(str(result.get("output", "")))
    except json.JSONDecodeError:
        return None
    status = body.get("status", {})
    if not isinstance(status, dict):
        return None
    current_metric = status.get("currentMetrics", [])
    utilization: int | None = None
    if isinstance(current_metric, list) and current_metric:
        resource = current_metric[0].get("resource", {})
        current = resource.get("current", {}) if isinstance(resource, dict) else {}
        value = current.get("averageUtilization") if isinstance(current, dict) else None
        utilization = value if isinstance(value, int) else None
    current_replicas = status.get("currentReplicas")
    desired_replicas = status.get("desiredReplicas")
    if not isinstance(current_replicas, int) or not isinstance(desired_replicas, int):
        return None
    return {
        "current_replicas": current_replicas,
        "desired_replicas": desired_replicas,
        "cpu_utilization_percent": utilization,
    }


def _hpa_status_available(result: dict[str, Any]) -> bool:
    if result["returncode"] != 0:
        return False
    try:
        body = json.loads(result["output"])
    except json.JSONDecodeError:
        return False
    status = body.get("status", {})
    return isinstance(status.get("currentReplicas"), int) and isinstance(
        status.get("desiredReplicas"), int
    )


def _run_kubectl(arguments: Sequence[str], *, timeout_seconds: int) -> dict[str, Any]:
    try:
        result = subprocess.run(
            ["kubectl", *arguments],
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except FileNotFoundError as exc:
        return {"returncode": 127, "output": str(exc)}
    except subprocess.TimeoutExpired as exc:
        return {"returncode": 124, "output": str(exc)}
    return {"returncode": result.returncode, "output": (result.stdout + result.stderr).strip()}
def _gateway_hpa_target_is_gateway(hpa: dict[str, Any]) -> bool:
    spec = hpa.get("spec", {})
    target = spec.get("scaleTargetRef", {})
    return (
        hpa.get("apiVersion") == "autoscaling/v2"
        and hpa.get("kind") == "HorizontalPodAutoscaler"
        and target.get("kind") == "Deployment"
        and target.get("name") == "gateway"
    )


def _hpa_bounds_are_valid(hpa: dict[str, Any]) -> bool:
    spec = hpa.get("spec", {})
    minimum = spec.get("minReplicas")
    maximum = spec.get("maxReplicas")
    return (
        isinstance(minimum, int)
        and isinstance(maximum, int)
        and minimum >= 2
        and maximum <= 5
        and minimum < maximum
    )


def _hpa_cpu_target(hpa: dict[str, Any]) -> int | None:
    metrics = hpa.get("spec", {}).get("metrics", [])
    for metric in metrics:
        resource = metric.get("resource", {}) if isinstance(metric, dict) else {}
        target = resource.get("target", {}) if isinstance(resource, dict) else {}
        if (
            isinstance(metric, dict)
            and metric.get("type") == "Resource"
            and resource.get("name") == "cpu"
            and target.get("type") == "Utilization"
        ):
            value = target.get("averageUtilization")
            return value if isinstance(value, int) else None
    return None


def _rolling_update_is_valid(deployment: dict[str, Any]) -> bool:
    spec = deployment.get("spec", {})
    strategy = spec.get("strategy", {})
    rolling = strategy.get("rollingUpdate", {})
    return bool(
        spec.get("revisionHistoryLimit") == 3
        and strategy.get("type") == "RollingUpdate"
        and rolling.get("maxUnavailable") == 0
        and rolling.get("maxSurge") == 1
    )


def _selector_matches_template(deployment: dict[str, Any]) -> bool:
    spec = deployment.get("spec", {})
    selector = spec.get("selector", {})
    template = spec.get("template", {})
    return bool(selector.get("matchLabels") == template.get("metadata", {}).get("labels"))


def _probes_and_resources_present(deployment: dict[str, Any]) -> bool:
    containers = deployment.get("spec", {}).get("template", {}).get("spec", {}).get(
        "containers", []
    )
    return bool(containers) and all(
        isinstance(container, dict)
        and {"readinessProbe", "livenessProbe", "resources"} <= set(container)
        for container in containers
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest-dir", type=Path, default=DEFAULT_MANIFEST_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--live", action="store_true", help="inspect the live cluster")
    parser.add_argument(
        "--exercise-rollback",
        action="store_true",
        help="perform a controlled bad gateway rollout and undo it",
    )
    parser.add_argument(
        "--observe-hpa",
        action="store_true",
        help="poll HPA status for bounded, read-only scaling evidence",
    )
    parser.add_argument("--hpa-observation-seconds", type=int, default=30)
    parser.add_argument(
        "--require-hpa-scale-out",
        action="store_true",
        help="fail unless the observed window contains a scale-out event",
    )
    parser.add_argument("--namespace", default="idea-validator")
    args = parser.parse_args()
    report = verify_rollout_policy(load_manifests(args.manifest_dir))
    if args.live:
        live = verify_live_rollout(
            namespace=args.namespace,
            exercise_rollback=args.exercise_rollback,
            observe_hpa=args.observe_hpa,
            observation_seconds=args.hpa_observation_seconds,
            require_scale_out=args.require_hpa_scale_out,
        )
        report["live"] = live
        report["passed"] = report["passed"] and live["passed"]
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return int(not report["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
