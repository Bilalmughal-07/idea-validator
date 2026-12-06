"""Verify scheduled collection/evaluation jobs and PVC-backed baseline contracts."""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "k8s" / "jobs.yaml"
DEFAULT_BASELINE = ROOT / "eval" / "retrieval" / "baseline.json"
DEFAULT_CORPUS_INPUT = ROOT / "data" / "local" / "corpus" / "cards.jsonl"


def verify_scheduled_evaluation(
    manifest_path: Path = DEFAULT_MANIFEST,
    baseline_path: Path = DEFAULT_BASELINE,
) -> dict[str, Any]:
    documents = [
        document
        for document in yaml.safe_load_all(manifest_path.read_text(encoding="utf-8"))
        if document
    ]
    jobs = {
        document.get("metadata", {}).get("name"): document
        for document in documents
        if document.get("kind") == "CronJob"
    }
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    collection = jobs.get("collection-refresh", {})
    retrieval = jobs.get("retrieval-evaluation", {})
    checks = {
        "collection_refresh_present": "collection-refresh" in jobs,
        "retrieval_evaluation_present": "retrieval-evaluation" in jobs,
        "schedules_are_defined": all(job.get("spec", {}).get("schedule") for job in jobs.values()),
        "concurrency_is_bounded": all(
            job.get("spec", {}).get("concurrencyPolicy") == "Forbid" for job in jobs.values()
        ),
        "failure_retry_policy": all(
            job.get("spec", {}).get("jobTemplate", {}).get("spec", {}).get("backoffLimit", 0) >= 1
            for job in jobs.values()
        ),
        "failed_history_is_retained": all(
            job.get("spec", {}).get("failedJobsHistoryLimit", 0) >= 1 for job in jobs.values()
        ),
        "collection_command_is_bounded": _command_contains(
            collection, "scripts.collect_corpus", "--target", "1500",
            "--max-runtime-seconds", "900",
        ) and all(
            0 < job.get("spec", {}).get("jobTemplate", {}).get("spec", {}).get(
                "activeDeadlineSeconds", 0
            ) <= 1800 for job in jobs.values()
        ),
        "missed_schedules_bounded": all(
            0 < job.get("spec", {}).get("startingDeadlineSeconds", 0) <= 300
            and job.get("spec", {}).get("timeZone") == "Etc/UTC"
            for job in jobs.values()
        ),
        "retrieval_command_compares_baseline": _command_contains(
            retrieval,
            "scripts.evaluate_retrieval",
            "--input",
            "/var/lib/idea-validator/corpus/cards.jsonl",
            "--report",
        )
        and baseline_path.is_file(),
        "retrieval_report_is_pvc_backed": _uses_pvc_report_path(retrieval),
        "collection_artifacts_are_pvc_backed": _uses_pvc_report_path(collection),
        "scheduled_failures_restart": all(
            _pod_restart_policy(job) == "OnFailure" for job in jobs.values()
        ),
        "baseline_has_quality_gate_fields": {
            "total_cases",
            "passed_cases",
            "citation_coverage",
        }
        <= set(baseline),
    }
    missing = sorted(name for name, passed in checks.items() if not passed)
    return {
        "mode": "manifest-and-baseline-contract",
        "live_scheduled_runs_verified": False,
        "manifest": _display_path(manifest_path),
        "baseline": _display_path(baseline_path),
        "checks": checks,
        "missing_checks": missing,
        "passed": not missing,
    }


def run_local_evaluation(input_path: Path = DEFAULT_CORPUS_INPUT) -> dict[str, Any]:
    """Run the real retrieval gate against a persisted corpus snapshot."""

    with tempfile.TemporaryDirectory(prefix="idea-validator-nightly-") as directory:
        report_path = Path(directory) / "retrieval.json"
        if not input_path.is_file():
            return {
                "command": f"python -m scripts.evaluate_retrieval --input {input_path}",
                "input": str(input_path),
                "returncode": 2,
                "quality_gate": False,
                "dataset": None,
                "stdout": "",
                "stderr": f"corpus snapshot is missing: {input_path}",
                "passed": False,
            }
        result = subprocess.run(
            [
                "python",
                "-m",
                "scripts.evaluate_retrieval",
                "--input",
                str(input_path),
                "--report",
                str(report_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        report: dict[str, Any] = {}
        if report_path.is_file():
            loaded = json.loads(report_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                report = loaded
        return {
            "command": (
                "python -m scripts.evaluate_retrieval --input <corpus snapshot> "
                "--report <temporary path>"
            ),
            "input": str(input_path),
            "returncode": result.returncode,
            "quality_gate": report.get("quality_gate", {}).get("passed") is True,
            "dataset": report.get("dataset"),
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
            "passed": (
                result.returncode == 0
                and report.get("quality_gate", {}).get("passed") is True
            ),
        }


def _command_contains(job: dict[str, Any], *fragments: str) -> bool:
    template = job.get("spec", {}).get("jobTemplate", {}).get("spec", {}).get("template", {})
    spec = template.get("spec", {})
    containers = [*spec.get("initContainers", []), *spec.get("containers", [])]
    command_text = " ".join(
        str(value)
        for container in containers
        for key in ("command", "args")
        for value in container.get(key, [])
    )
    return all(fragment in command_text for fragment in fragments)


def _uses_pvc_report_path(job: dict[str, Any]) -> bool:
    pod_spec = job.get("spec", {}).get("jobTemplate", {}).get("spec", {}).get("template", {})
    pod_spec = pod_spec.get("spec", {})
    volumes = pod_spec.get("volumes", [])
    mounts = [
        mount
        for container in pod_spec.get("containers", [])
        for mount in container.get("volumeMounts", [])
    ]
    return any(
        volume.get("name") == "corpus-artifacts"
        and volume.get("persistentVolumeClaim", {}).get("claimName") == "corpus-artifacts"
        for volume in volumes
    ) and any(
        mount.get("name") == "corpus-artifacts"
        and mount.get("mountPath") == "/var/lib/idea-validator"
        and not mount.get("readOnly", False)
        for mount in mounts
    )


def _pod_restart_policy(job: dict[str, Any]) -> str | None:
    pod = job.get("spec", {}).get("jobTemplate", {}).get("spec", {}).get("template", {})
    policy = pod.get("spec", {}).get("restartPolicy")
    return policy if isinstance(policy, str) else None


def _display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--run-local",
        action="store_true",
        help="execute the real retrieval evaluation with a temporary report",
    )
    args = parser.parse_args()
    report = verify_scheduled_evaluation(args.manifest, args.baseline)
    if args.run_local:
        report["local_evaluation"] = run_local_evaluation()
        report["passed"] = report["passed"] and report["local_evaluation"]["passed"]
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return int(not report["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
