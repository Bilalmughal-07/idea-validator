"""Deploy a rendered staging release and verify the gateway before scheduling jobs."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

NAMESPACE = "idea-validator"
SMOKE_PATH = Path(__file__).with_name("smoke_core.py")
MIGRATIONS = SMOKE_PATH.parents[1] / "services" / "profile" / "migrations"


class StagingCluster:
    def __init__(self, context: str) -> None:
        self.command = ["kubectl", "--context", context, "--namespace", NAMESPACE]

    def run(self, *args: str, capture: bool = False, payload: str | None = None) -> str:
        process = subprocess.run(
            [*self.command, *args], check=True, timeout=150,
            text=True, stdout=subprocess.PIPE if capture else None, input=payload,
        )
        return process.stdout if capture else ""

    def apply(self, path: Path) -> None:
        self.run("apply", "-f", str(path))

    def revisions(self, names: list[str]) -> dict[str, str | None]:
        output = self.run("get", "deployments", "-o", "json", capture=True)
        active = {item["metadata"]["name"]: item for item in json.loads(output)["items"]}
        revisions: dict[str, str | None] = {}
        for name in names:
            if name not in active:
                revisions[name] = None
                continue
            self.wait(f"deployment/{name}")
            current = self.run("get", f"deployment/{name}", "-o", "json", capture=True)
            revision = json.loads(current)["metadata"].get("annotations", {}).get(
                "deployment.kubernetes.io/revision"
            )
            if not revision or not revision.isdecimal():
                raise RuntimeError(f"Cannot determine the current rollout revision for {name}.")
            revisions[name] = revision
        return revisions

    def wait(self, resource: str) -> None:
        self.run("rollout", "status", resource, "--timeout=120s")

    def rollback(self, revisions: dict[str, str | None]) -> None:
        for name, revision in revisions.items():
            resource = f"deployment/{name}"
            try:
                if revision is None:
                    self.run("delete", resource, "--ignore-not-found=true")
                else:
                    self.run("rollout", "undo", resource, f"--to-revision={revision}")
                    self.wait(resource)
            except (subprocess.SubprocessError, OSError) as exc:
                print(f"Rollback failed for {resource}: {exc}", file=sys.stderr)


def deploy(cluster: StagingCluster, release: Path, niche: str) -> None:
    names = (release / "deployments.txt").read_text(encoding="utf-8").splitlines()
    if not names:
        raise ValueError("The staging release contains no deployments.")
    cluster.run("get", "secret/idea-validator-secrets", "-o", "name")
    previous = cluster.revisions(names)
    cluster.apply(release / "platform.yaml")
    cluster.wait("statefulset/postgres")
    cluster.wait("deployment/redis")
    for migration in sorted(MIGRATIONS.glob("*.sql")):
        cluster.run(
            "exec", "-i", "statefulset/postgres", "--", "psql", "--no-psqlrc",
            "--set", "ON_ERROR_STOP=1", "--single-transaction", "--username", "idea_validator",
            "--dbname", "idea_validator", "--file", "-",
            payload=migration.read_text(encoding="utf-8"),
        )
    try:
        cluster.apply(release / "deployments.yaml")
        for name in names:
            cluster.wait(f"deployment/{name}")
        cluster.run(
            "exec", "-i", "deployment/gateway", "--", "python", "-",
            "--base-url", "http://gateway:8000", "--niche", niche,
            payload=SMOKE_PATH.read_text(encoding="utf-8"),
        )
    except (subprocess.SubprocessError, OSError):
        cluster.rollback(previous)
        raise
    cluster.apply(release / "schedules.yaml")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", required=True)
    parser.add_argument("--release", type=Path, required=True)
    parser.add_argument("--niche", required=True)
    args = parser.parse_args()
    if not args.context.strip() or not args.niche.strip():
        parser.error("A staging context and a niche backed by the staging corpus are required.")
    deploy(StagingCluster(args.context), args.release, args.niche)


if __name__ == "__main__":
    main()
