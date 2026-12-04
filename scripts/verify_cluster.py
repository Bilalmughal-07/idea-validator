"""Validate Kubernetes manifests or collect bounded live-cluster evidence."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_DIR = ROOT / "k8s"
REQUIRED_KINDS = {
    "Namespace",
    "ConfigMap",
    "Secret",
    "Deployment",
    "StatefulSet",
    "Service",
    "PersistentVolumeClaim",
    "CronJob",
}
REQUIRED_POLICIES = {"default-deny-egress", "allow-dns-and-internal-services"}


def load_manifests(manifest_dir: Path = MANIFEST_DIR) -> list[dict[str, Any]]:
    documents: list[dict[str, Any]] = []
    for path in sorted(manifest_dir.glob("*.yaml")):
        for document in yaml.safe_load_all(path.read_text(encoding="utf-8")):
            if isinstance(document, dict):
                documents.append(document)
    return documents


def manifest_report(documents: list[dict[str, Any]]) -> dict[str, Any]:
    kinds = Counter(str(document.get("kind", "")) for document in documents)
    names = {
        str(document.get("metadata", {}).get("name", ""))
        for document in documents
        if isinstance(document.get("metadata"), dict)
    }
    deployments = [
        document
        for document in documents
        if document.get("kind") == "Deployment"
        and isinstance(document.get("metadata"), dict)
        and document["metadata"].get("name") != "redis"
    ]
    probe_complete = all(
        isinstance(document.get("spec"), dict)
        and isinstance(document["spec"].get("template"), dict)
        and isinstance(document["spec"]["template"].get("spec"), dict)
        and isinstance(document["spec"]["template"]["spec"].get("containers"), list)
        and all(
            isinstance(container, dict)
            and {"readinessProbe", "livenessProbe", "resources"} <= set(container)
            for container in document["spec"]["template"]["spec"]["containers"]
        )
        for document in deployments
    )
    rollout_complete = all(
        isinstance(document.get("spec"), dict)
        and document["spec"].get("revisionHistoryLimit") == 3
        and isinstance(document["spec"].get("strategy"), dict)
        and document["spec"]["strategy"].get("type") == "RollingUpdate"
        for document in deployments
    )
    service_names = {
        str(document.get("metadata", {}).get("name", ""))
        for document in documents
        if document.get("kind") == "Service" and isinstance(document.get("metadata"), dict)
    }
    policy_names = {
        str(document.get("metadata", {}).get("name", ""))
        for document in documents
        if document.get("kind") == "NetworkPolicy"
        and isinstance(document.get("metadata"), dict)
    }
    hpa_present = "gateway" in names and any(
        document.get("kind") == "HorizontalPodAutoscaler"
        and isinstance(document.get("metadata"), dict)
        and document["metadata"].get("name") == "gateway"
        for document in documents
    )
    scheduled_jobs_present = {
        str(document.get("metadata", {}).get("name", ""))
        for document in documents
        if document.get("kind") == "CronJob" and isinstance(document.get("metadata"), dict)
    } >= {"collection-refresh", "retrieval-evaluation"}
    return {
        "manifest_count": len(documents),
        "kinds": dict(sorted(kinds.items())),
        "required_kinds_present": REQUIRED_KINDS <= set(kinds),
        "service_names": sorted(service_names),
        "required_services_present": {
            "gateway",
            "profile",
            "collection",
            "retrieval",
            "guardrails",
            "agents",
            "orchestration",
            "scoring",
            "verdict",
            "agentops",
            "tool-gateway",
        }
        <= service_names,
        "required_policies_present": REQUIRED_POLICIES <= policy_names,
        "application_probes_complete": probe_complete,
        "rolling_update_complete": rollout_complete,
        "gateway_hpa_present": hpa_present,
        "scheduled_jobs_present": scheduled_jobs_present,
    }


def run_kubectl(arguments: list[str], context: str | None = None) -> dict[str, Any]:
    arguments = [*(["--context", context] if context else []), *arguments]
    try:
        completed = subprocess.run(
            ["kubectl", *arguments],
            capture_output=True,
            text=True,
            check=False,
            timeout=180,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        return {
            "command": "kubectl " + " ".join(arguments),
            "returncode": 124,
            "output": str(exc),
        }
    return {
        "command": "kubectl " + " ".join(arguments),
        "returncode": completed.returncode,
        "output": (completed.stdout + completed.stderr).strip(),
    }


def live_report(namespace: str, context: str | None = None) -> dict[str, Any]:
    if shutil.which("kubectl") is None:
        raise RuntimeError("kubectl is required for live evidence; use --manifest-only locally")
    commands = [
        ["apply", "--dry-run=client", "-f", str(MANIFEST_DIR)],
        ["get", "namespace", namespace],
        [
            "-n",
            namespace,
            "wait",
            "--for=condition=Available",
            "deployment",
            "--all",
            "--timeout=180s",
        ],
        [
            "-n",
            namespace,
            "rollout",
            "status",
            "statefulset/postgres",
            "--timeout=180s",
        ],
        [
            "-n",
            namespace,
            "get",
            "deployments,statefulsets,pods,services,endpoints,pvc,hpa,networkpolicy,cronjobs,jobs",
        ],
        ["-n", namespace, "get", "configmap", "idea-validator-config"],
        ["-n", namespace, "get", "secret", "idea-validator-secrets"],
        [
            "-n",
            namespace,
            "logs",
            "-l",
            "app=gateway",
            "--tail=100",
            "--prefix",
        ],
    ]
    results = [run_kubectl(command, context) for command in commands]
    inventory = run_kubectl(["-n", namespace, "get", "deployments", "-o", "json"], context)
    required = {
        document["metadata"]["name"] for document in load_manifests()
        if document.get("kind") == "Deployment"
    }
    ready: set[str] = set()
    if inventory["returncode"] == 0:
        try:
            for item in json.loads(inventory["output"])["items"]:
                spec, status = item.get("spec", {}), item.get("status", {})
                desired = spec.get("replicas", 1)
                if (
                    desired >= 1 and status.get("availableReplicas", 0) >= desired
                    and status.get("updatedReplicas", 0) >= desired
                    and status.get("observedGeneration", 0) >= item["metadata"]["generation"]
                ):
                    ready.add(item["metadata"]["name"])
        except (ValueError, KeyError, TypeError):
            pass
    # Raw Deployment JSON may contain literal environment values. Retain only
    # inventory checks in the public evidence, never the complete pod specs.
    missing = sorted(required - ready)
    return {
        "mode": "live",
        "context": context,
        "namespace": namespace,
        "commands": results,
        "missing_or_unready_deployments": missing,
        "passed": not missing and all(result["returncode"] == 0 for result in results),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest-only", action="store_true")
    parser.add_argument("--namespace", default="idea-validator")
    parser.add_argument("--context")
    args = parser.parse_args()

    report = manifest_report(load_manifests())
    report["mode"] = "manifest-only"
    if args.manifest_only:
        print(json.dumps(report, indent=2, sort_keys=True))
        return int(
            not all(
                report[key]
                for key in (
                    "required_kinds_present",
                    "required_services_present",
                    "required_policies_present",
                    "application_probes_complete",
                    "rolling_update_complete",
                    "gateway_hpa_present",
                    "scheduled_jobs_present",
                )
            )
        )

    try:
        live = live_report(args.namespace, args.context)
    except RuntimeError as exc:
        parser.error(str(exc))
    print(json.dumps({"manifests": report, "live": live}, indent=2, sort_keys=True))
    return int(not live["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
