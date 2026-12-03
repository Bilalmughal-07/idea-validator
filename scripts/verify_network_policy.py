"""Verify Kubernetes egress manifests and optionally probe a running test deployment."""

from __future__ import annotations

import argparse
import json
import subprocess
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any
from uuid import uuid4

import yaml  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST_DIR = ROOT / "k8s"
DEFAULT_OUTPUT = ROOT / "docs" / "evidence" / "NETWORK_POLICY_2026-12-01.json"
WIDE_CIDRS = {"0.0.0.0/0", "::/0"}
REQUIRED_INTERNAL_PORTS = {
    ("UDP", 53),
    ("TCP", 53),
    ("TCP", 8000),
    ("TCP", 5432),
    ("TCP", 6379),
}
M5_SELECTOR = {"app": "tool-gateway"}
PUBLIC_PROBE = """
import json
import socket
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

result = {"dns": False, "reachable": False}
try:
    socket.getaddrinfo("api.github.com", 443)
    result["dns"] = True
    request = Request("https://api.github.com/rate_limit", headers={
        "User-Agent": "IdeaValidator-CNI-probe/1.0"
    })
    with build_opener(ProxyHandler({})).open(request, timeout=5) as response:
        result.update(reachable=True, http=response.status)
except HTTPError as error:
    result.update(reachable=True, http=error.code)
except URLError as error:
    result["reason"] = type(error.reason).__name__
except OSError as error:
    result["reason"] = type(error).__name__
print(json.dumps(result))
"""


def load_policies(manifest_dir: Path = DEFAULT_MANIFEST_DIR) -> list[dict[str, Any]]:
    policies: list[dict[str, Any]] = []
    for path in sorted(manifest_dir.glob("*.yaml")):
        for document in yaml.safe_load_all(path.read_text(encoding="utf-8")):
            if isinstance(document, dict) and document.get("kind") == "NetworkPolicy":
                policies.append(document)
    return policies


def verify_network_policy(policies: Iterable[dict[str, Any]]) -> dict[str, Any]:
    policy_list = list(policies)
    by_name = {
        str(policy.get("metadata", {}).get("name", "")): policy for policy in policy_list
    }
    default_deny = by_name.get("default-deny-egress", {})
    internal_allow = by_name.get("allow-dns-and-internal-services", {})
    internet_policies = [policy for policy in policy_list if _has_wide_egress(policy)]
    m5_policy = by_name.get("collection-internet-egress", {})
    checks = {
        "default_deny_present": _is_egress_policy(default_deny)
        and default_deny.get("spec", {}).get("podSelector") == {},
        "internal_allow_present": _is_egress_policy(internal_allow),
        "internal_dns_and_service_ports_bounded": _ports(internal_allow)
        >= REQUIRED_INTERNAL_PORTS,
        "exactly_one_wide_internet_policy": len(internet_policies) == 1,
        "wide_internet_policy_is_m5": m5_policy in internet_policies
        and _selector(m5_policy) == M5_SELECTOR,
        "m5_internet_ports_bounded": _ports(m5_policy) == {("TCP", 80), ("TCP", 443)},
        "non_m5_workloads_have_no_wide_egress": all(
            _selector(policy) == M5_SELECTOR for policy in internet_policies
        ),
    }
    missing = sorted(name for name, passed in checks.items() if not passed)
    return {
        "mode": "manifest-only",
        "live_cni_enforcement_verified": False,
        "policy_count": len(policy_list),
        "policy_names": sorted(by_name),
        "checks": checks,
        "missing_checks": missing,
        "passed": not missing,
    }


def verify_live_network_policy(
    *,
    namespace: str = "idea-validator",
    kubectl: str = "kubectl",
    timeout_seconds: int = 120,
) -> dict[str, Any]:
    """Run bounded network probes and fail closed when the cluster is unavailable."""

    readiness = _run_kubectl(
        kubectl,
        ["get", "namespace", namespace, "--request-timeout=10s"],
        timeout_seconds=timeout_seconds,
    )
    if readiness["returncode"] != 0:
        return {
            "mode": "live",
            "live_cni_enforcement_verified": False,
            "cluster_ready": False,
            "error": readiness["stderr"] or readiness["stdout"],
            "probes": {},
            "passed": False,
        }

    probes = {
        "non_collection_public_denied": _run_probe(
            kubectl,
            namespace,
            label=None,
            command=["curl", "-fsS", "--max-time", "10", "https://example.com"],
            expect_success=False,
            timeout_seconds=timeout_seconds,
        ),
        "non_collection_internal_allowed": _run_probe(
            kubectl,
            namespace,
            label=None,
            command=["curl", "-fsS", "--max-time", "10", "http://retrieval:8000/health"],
            expect_success=True,
            timeout_seconds=timeout_seconds,
        ),
        "collection_public_https_allowed": _run_probe(
            kubectl,
            namespace,
            label="app=collection",
            command=["curl", "-fsS", "--max-time", "10", "https://example.com"],
            expect_success=True,
            timeout_seconds=timeout_seconds,
        ),
    }
    passed = all(probe["passed"] for probe in probes.values())
    return {
        "mode": "live",
        "live_cni_enforcement_verified": passed,
        "cluster_ready": True,
        "probes": probes,
        "passed": passed,
    }


def _run_probe(
    kubectl: str,
    namespace: str,
    *,
    label: str | None,
    command: Sequence[str],
    expect_success: bool,
    timeout_seconds: int,
) -> dict[str, Any]:
    name = f"network-policy-probe-{uuid4().hex[:8]}"
    args = [
        "run",
        name,
        "--namespace",
        namespace,
        "--rm",
        "--attach",
        "--restart=Never",
        "--image=curlimages/curl:8.11.1",
    ]
    if label:
        args.append(f"--labels={label}")
    args.extend(["--command", "--", *command])
    result = _run_kubectl(kubectl, args, timeout_seconds=timeout_seconds)
    passed = (result["returncode"] == 0) is expect_success
    return {**result, "expected_success": expect_success, "passed": passed}


def _run_kubectl(
    kubectl: str,
    args: Sequence[str],
    *,
    timeout_seconds: int,
) -> dict[str, Any]:
    try:
        result = subprocess.run(
            [kubectl, *args],
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except FileNotFoundError as exc:
        return {"returncode": 127, "stdout": "", "stderr": str(exc)}
    except subprocess.TimeoutExpired as exc:
        return {
            "returncode": 124,
            "stdout": str(exc.stdout or ""),
            "stderr": str(exc.stderr or "command timed out"),
        }
    return {
        "returncode": result.returncode,
        "stdout": result.stdout.strip(),
        "stderr": result.stderr.strip(),
    }
def _is_egress_policy(policy: dict[str, Any]) -> bool:
    return "Egress" in policy.get("spec", {}).get("policyTypes", [])


def _selector(policy: dict[str, Any]) -> dict[str, Any]:
    selector = policy.get("spec", {}).get("podSelector", {})
    return selector.get("matchLabels", {}) if isinstance(selector, dict) else {}


def _has_wide_egress(policy: dict[str, Any]) -> bool:
    for rule in policy.get("spec", {}).get("egress", []):
        for peer in rule.get("to", []):
            if peer.get("ipBlock", {}).get("cidr") in WIDE_CIDRS:
                return True
    return False


def _ports(policy: dict[str, Any]) -> set[tuple[str, int]]:
    ports: set[tuple[str, int]] = set()
    for rule in policy.get("spec", {}).get("egress", []):
        for port in rule.get("ports", []):
            if isinstance(port, dict) and isinstance(port.get("port"), int):
                ports.add((str(port.get("protocol", "TCP")), port["port"]))
    return ports


def live_probe(context: str, namespace: str, deployments: list[str]) -> dict[str, Any]:
    observations = {}
    for name in deployments:
        command = [
            "kubectl", "--context", context, "--namespace", namespace, "--request-timeout=15s",
            "exec", "-i", f"deployment/{name}", "--", "python", "-",
        ]
        result = subprocess.run(
            command, input=PUBLIC_PROBE, capture_output=True, text=True, check=False, timeout=20
        )
        if result.returncode:
            raise RuntimeError(f"{name}: {result.stderr.strip()}")
        observations[name] = json.loads(result.stdout)
    verified = all(
        result["dns"] and result["reachable"] == (name == "tool-gateway")
        for name, result in observations.items()
    )
    return {"namespace": namespace, "workloads": observations, "passed": verified}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest-dir", type=Path, default=DEFAULT_MANIFEST_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--live", action="store_true", help="run bounded kubectl network probes")
    parser.add_argument("--context", help="Explicit kubeconfig context for live evidence")
    parser.add_argument("--namespace", default="idea-validator")
    parser.add_argument("--deployment", action="append", default=[])
    args = parser.parse_args()
    report = verify_network_policy(load_policies(args.manifest_dir))
    if args.context:
        deployments = args.deployment or ["collection", "gateway", "tool-gateway"]
        if "tool-gateway" not in deployments or len(set(deployments)) < 2:
            parser.error("live verification requires M5 and at least one non-M5 deployment")
        live = live_probe(args.context, args.namespace, deployments)
        report.update(
            mode="live", live=live, live_cni_enforcement_verified=live["passed"],
            passed=report["passed"] and live["passed"],
        )
    elif args.live:
        report["live"] = verify_live_network_policy(namespace=args.namespace)
        report["passed"] = report["passed"] and report["live"]["passed"]
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return int(not report["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
