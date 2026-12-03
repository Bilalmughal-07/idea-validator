"""Verify the manifest-level scope of Kubernetes egress policies."""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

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
    collection_policy = by_name.get("collection-internet-egress", {})
    checks = {
        "default_deny_present": _is_egress_policy(default_deny)
        and default_deny.get("spec", {}).get("podSelector") == {},
        "internal_allow_present": _is_egress_policy(internal_allow),
        "internal_dns_and_service_ports_bounded": _ports(internal_allow)
        >= REQUIRED_INTERNAL_PORTS,
        "exactly_one_wide_internet_policy": len(internet_policies) == 1,
        "wide_internet_policy_is_collection": _selector(collection_policy)
        == {"app": "collection"},
        "collection_internet_ports_bounded": _ports(collection_policy)
        >= {("TCP", 80), ("TCP", 443)},
        "non_collection_workloads_have_no_wide_egress": all(
            _selector(policy) == {"app": "collection"} for policy in internet_policies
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest-dir", type=Path, default=DEFAULT_MANIFEST_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    report = verify_network_policy(load_policies(args.manifest_dir))
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return int(not report["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
