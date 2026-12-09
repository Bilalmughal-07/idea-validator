"""Deploy a rendered staging release and verify the gateway before scheduling jobs."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any

from scripts.audit_corpus import audit_manifest, audit_records, read_records
from scripts.verify_network_policy import live_probe

NAMESPACE = "idea-validator"
SMOKE_PATH = Path(__file__).with_name("smoke_core.py")
MIGRATIONS = SMOKE_PATH.parents[1] / "services" / "profile" / "migrations"


class StagingCluster:
    def __init__(self, context: str) -> None:
        if not context.strip():
            raise ValueError("An explicit staging context is required")
        self.context = context
        self.command = ["kubectl", "--context", context, "--namespace", NAMESPACE]

    def run(
        self, *args: str, capture: bool = False, payload: str | None = None,
        timeout_seconds: int = 330,
    ) -> str:
        process = subprocess.run(
            [*self.command, *args], check=True, timeout=timeout_seconds,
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
        self.run("rollout", "status", resource, "--timeout=300s")

    def rollback(self, revisions: dict[str, str | None]) -> None:
        errors = []
        for name, revision in revisions.items():
            resource = f"deployment/{name}"
            try:
                if revision is None:
                    self.run("delete", resource, "--ignore-not-found=true")
                else:
                    self.run("rollout", "undo", resource, f"--to-revision={revision}")
                    self.wait(resource)
            except (subprocess.SubprocessError, OSError) as exc:
                errors.append(f"{resource}: {type(exc).__name__}")
        if errors:
            raise RuntimeError("Rollback incomplete: " + ", ".join(errors))

    def snapshot_schedules(self) -> dict[str, Any]:
        raw = json.loads(self.run("get", "cronjobs", "-o", "json", capture=True))
        for item in raw["items"]:
            if item["metadata"]["name"] in {"collection-refresh", "retrieval-evaluation"}:
                if item.get("status", {}).get("active"):
                    raise RuntimeError("Wait for active scheduled jobs before promoting a release")
        return {
            item["metadata"]["name"]: {
                "apiVersion": item["apiVersion"], "kind": "CronJob",
                "metadata": {"name": item["metadata"]["name"], "namespace": NAMESPACE},
                "spec": item["spec"],
            }
            for item in raw["items"]
            if item["metadata"]["name"] in {"collection-refresh", "retrieval-evaluation"}
        }

    def seed_corpus(self, path: Path) -> None:
        """Seed an empty PVC with audited public data; preserve existing snapshots."""
        manifest = path.with_name(f"{path.stem}.manifest.json")
        records = read_records(path)
        if (
            not audit_records(records)["passed"]
            or not audit_manifest(path, manifest, records)["passed"]
        ):
            raise ValueError("Staging corpus must pass the 1,500-card/three-source manifest audit")
        code = """
import json, os, sys, tempfile
from pathlib import Path
data = json.load(sys.stdin)
target = Path('/var/lib/idea-validator/corpus/cards.jsonl')
target.parent.mkdir(parents=True, exist_ok=True)
if not target.exists():
    for dest, value in [(target, data['snapshot']),
                        (target.with_name('cards.manifest.json'), data['manifest'])]:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\\n',
                                         dir=target.parent, delete=False) as handle:
            handle.write(value)
            temp = handle.name
        os.replace(temp, dest)
"""
        self.run(
            "exec", "-i", "deployment/collection", "--", "python", "-c", code,
            payload=json.dumps({"snapshot": path.read_text(encoding="utf-8"),
                                "manifest": manifest.read_text(encoding="utf-8")}),
        )
        self.run(
            "exec", "deployment/collection", "--", "python", "-m", "scripts.audit_corpus",
            "/var/lib/idea-validator/corpus/cards.jsonl", "--manifest",
            "/var/lib/idea-validator/corpus/cards.manifest.json",
        )


def write_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    path.chmod(0o600)


def recover(cluster: StagingCluster, path: Path) -> None:
    state = json.loads(path.read_text(encoding="utf-8"))
    if state["context"] != cluster.context or state["namespace"] != NAMESPACE:
        raise ValueError("Recovery journal belongs to another cluster or namespace")
    if state.get("recovered") or not state.get("mutation_started"):
        return
    errors = []
    if state.get("schedules_changed"):
        for name in ("collection-refresh", "retrieval-evaluation"):
            try:
                previous = state["schedules"].get(name)
                if previous is None:
                    cluster.run("delete", f"cronjob/{name}", "--ignore-not-found=true")
                else:
                    # Replace the previous spec exactly; merge-patch would retain
                    # fields introduced by the failed release.
                    cluster.run(
                        "patch", f"cronjob/{name}", "--type=json", "-p",
                        json.dumps([{"op": "replace", "path": "/spec", "value": previous["spec"]}]),
                    )
            except (subprocess.SubprocessError, OSError) as exc:
                errors.append(f"cronjob/{name}: {type(exc).__name__}")
    try:
        if state.get("deployments_changed"):
            cluster.rollback(state["revisions"])
    except RuntimeError as exc:
        errors.append(str(exc))
    if errors:
        raise RuntimeError("Recovery incomplete: " + "; ".join(errors))
    state["recovered"] = True
    write_state(path, state)


def activate_schedules(cluster: StagingCluster, path: Path) -> None:
    state = json.loads(path.read_text(encoding="utf-8"))
    if (
        state["context"] != cluster.context or state["namespace"] != NAMESPACE
        or state.get("recovered") or not state.get("mutation_started")
    ):
        raise ValueError("Schedule activation requires the active release journal")
    try:
        for name in ("collection-refresh", "retrieval-evaluation"):
            cluster.run(
                "patch", f"cronjob/{name}", "--type=merge", "-p",
                json.dumps({"spec": {"suspend": False}}),
            )
    except (subprocess.SubprocessError, OSError):
        recover(cluster, path)
        raise


def deploy(
    cluster: StagingCluster, release: Path, niche: str, *,
    state_path: Path | None = None, failure_mode: str = "none",
    corpus_path: Path | None = None, require_m10: bool = False,
) -> None:
    names = (release / "deployments.txt").read_text(encoding="utf-8").splitlines()
    if not names:
        raise ValueError("The staging release contains no deployments.")
    state_path = state_path or release / "recovery.json"
    if state_path.exists():
        raise ValueError("Use a fresh recovery journal for each deployment")
    cluster.run("get", "secret/idea-validator-secrets", "-o", "name")
    previous = cluster.revisions(names)
    state: dict[str, Any] = {
        "context": cluster.context, "namespace": NAMESPACE,
        "revisions": previous, "schedules": cluster.snapshot_schedules(),
        "mutation_started": False, "deployments_changed": False,
        "schedules_changed": False, "recovered": False,
    }
    write_state(state_path, state)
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
        # Apply may partially succeed, so persist the boundary before mutation.
        state.update(mutation_started=True, schedules_changed=True)
        write_state(state_path, state)
        for name in state["schedules"]:
            cluster.run(
                "patch", f"cronjob/{name}", "--type=merge", "-p",
                json.dumps({"spec": {"suspend": True}}),
            )
        state["deployments_changed"] = True
        write_state(state_path, state)
        cluster.apply(release / "deployments.yaml")
        if failure_mode == "deploy":
            raise RuntimeError("Controlled deployment failure: staging promotion must roll back")
        for name in names:
            cluster.wait(f"deployment/{name}")
        if corpus_path is not None:
            cluster.seed_corpus(corpus_path)
        model_check = ("--require-m10",) if require_m10 else ()
        cluster.run(
            "exec", "-i", "deployment/gateway", "--", "python", "-",
            "--base-url", "http://gateway:8000", "--niche", niche, *model_check,
            payload=SMOKE_PATH.read_text(encoding="utf-8"),
            timeout_seconds=550,
        )
        if failure_mode == "smoke":
            raise RuntimeError("Controlled smoke failure: staging promotion must roll back")
        policy = live_probe(cluster.context, NAMESPACE, ["collection", "gateway", "tool-gateway"])
        if not policy["passed"]:
            raise RuntimeError("M5-only NetworkPolicy enforcement failed; schedules stay disabled")
        cluster.apply(release / "schedules.yaml")
    except (subprocess.SubprocessError, OSError, RuntimeError, ValueError):
        recover(cluster, state_path)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", required=True)
    parser.add_argument("--release", type=Path)
    parser.add_argument("--niche")
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--rollback", action="store_true")
    parser.add_argument("--activate-schedules", action="store_true")
    parser.add_argument("--failure-mode", choices=["none", "deploy", "smoke"], default="none")
    parser.add_argument("--corpus", type=Path, help="audited snapshot for an initially empty PVC")
    parser.add_argument("--require-m10", action="store_true")
    args = parser.parse_args()
    cluster = StagingCluster(args.context)
    if args.rollback and args.activate_schedules:
        parser.error("Choose recovery or activation, not both")
    if args.rollback:
        recover(cluster, args.state)
    elif args.activate_schedules:
        activate_schedules(cluster, args.state)
    else:
        if not args.release or not args.niche or not args.niche.strip():
            parser.error("Deployment requires --release and a corpus-backed --niche")
        deploy(
            cluster, args.release, args.niche,
            state_path=args.state, failure_mode=args.failure_mode,
            corpus_path=args.corpus, require_m10=args.require_m10,
        )


if __name__ == "__main__":
    main()
