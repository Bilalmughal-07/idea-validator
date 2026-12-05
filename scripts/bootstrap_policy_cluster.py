"""Create a separate kind/Calico acceptance cluster; never replace an existing cluster."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CALICO = "https://raw.githubusercontent.com/projectcalico/calico/v3.33.1/manifests"


def bootstrap(name: str, kubeconfig: Path, kind: str = "kind") -> None:
    if not re.fullmatch(r"idea-validator-[a-z0-9-]+", name):
        raise ValueError("Use a separate cluster name starting with idea-validator-")
    if kubeconfig.exists():
        raise ValueError("Use a new kubeconfig path; existing configuration is preserved")
    env = {**os.environ, "KUBECONFIG": str(kubeconfig.resolve())}
    clusters = subprocess.run(
        [kind, "get", "clusters"], check=True, capture_output=True, text=True, timeout=30,
    ).stdout.splitlines()
    if name in clusters:
        raise ValueError("Cluster already exists; inspect it before attempting recovery")
    subprocess.run(["docker", "info"], check=True, capture_output=True, timeout=30)
    kubeconfig.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [kind, "create", "cluster", "--name", name, "--config",
         str(ROOT / "deploy" / "kind-calico.yaml"), "--kubeconfig", str(kubeconfig)],
        check=True, timeout=600, env=env,
    )
    command = ["kubectl", "--context", f"kind-{name}"]
    # The vendor's manifest installation avoids the optional operator admission
    # API dependencies. Server-side apply handles the large CRD definitions.
    subprocess.run(
        [*command, "apply", "--server-side", "-f", f"{CALICO}/calico.yaml"],
        check=True, timeout=180, env=env,
    )
    for args in (
        ["-n", "kube-system", "wait", "--for=create", "daemonset/calico-node", "--timeout=180s"],
        ["-n", "kube-system", "rollout", "status", "daemonset/calico-node", "--timeout=180s"],
        ["wait", "--for=condition=Ready", "nodes", "--all", "--timeout=180s"],
    ):
        subprocess.run([*command, *args], check=True, timeout=200, env=env)
    print(f"Cluster ready: kind-{name}; kubeconfig={kubeconfig}")
    print("Run the M5 network probes after deploying all application workloads.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", default="idea-validator-staging")
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--kind", default="kind")
    args = parser.parse_args()
    bootstrap(args.name, args.kubeconfig, args.kind)


if __name__ == "__main__":
    main()
