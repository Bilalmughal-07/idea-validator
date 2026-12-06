"""Measure public-source and verdict drift after a successful corpus refresh."""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from tempfile import NamedTemporaryFile

from schemas import VerdictThresholds
from scripts.calibrate_verdicts import capture, predictions
from services.agentops.src.tracing import DriftAnalyzer


def report(corpus: Path, cases: Path, output: Path) -> None:
    snapshot = corpus.read_bytes()
    snapshot_sha = hashlib.sha256(snapshot).hexdigest()
    cards = [json.loads(line) for line in snapshot.splitlines() if line.strip()]
    reviewed = [
        json.loads(line) for line in cases.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    calibration = json.loads(cases.with_name("calibration.json").read_text(encoding="utf-8"))
    thresholds = VerdictThresholds.model_validate(calibration["selected_thresholds"])
    baseline = None
    if output.exists():
        previous = json.loads(output.read_text(encoding="utf-8"))
        if previous.get("snapshot_sha256") == snapshot_sha:
            print(json.dumps(previous, sort_keys=True))
            return
        baseline = previous["verdict_distribution"]
    captured = capture(reviewed, corpus)
    if hashlib.sha256(corpus.read_bytes()).hexdigest() != snapshot_sha:
        raise RuntimeError("corpus changed during drift evaluation; retry the job")
    verdicts = [row["system_verdict"] for row in predictions(captured, thresholds)]
    measured = DriftAnalyzer().analyze(cards, verdicts, baseline_distribution=baseline)
    result = {
        **asdict(measured),
        "observed_at": measured.observed_at.isoformat(),
        "snapshot_sha256": snapshot_sha,
        "card_count": len(cards),
        "verdict_count": len(verdicts),
        "baseline_available": baseline is not None,
        "distribution_shift": measured.distribution_shift if baseline is not None else None,
        "covered_niches": len({tag for row in cards for tag in row.get("niche_tags", [])}),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=output.parent, delete=False,
        ) as handle:
            staging = Path(handle.name)
            json.dump(result, handle, indent=2, sort_keys=True)
            handle.write("\n")
        staging.replace(output)
    finally:
        if staging is not None:
            staging.unlink(missing_ok=True)
    print(json.dumps(result, sort_keys=True))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", required=True, type=Path)
    parser.add_argument("--cases", default=Path("eval/verdict/reviewed-ideas.jsonl"), type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report(args.corpus, args.cases, args.output)


if __name__ == "__main__":
    main()
