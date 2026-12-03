"""Verify the manifest-level HPA and rollout policy contract."""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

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
    args = parser.parse_args()
    report = verify_rollout_policy(load_manifests(args.manifest_dir))
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return int(not report["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
