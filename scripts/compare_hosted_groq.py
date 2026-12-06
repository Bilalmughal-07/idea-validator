"""Capture free-tier Groq predictions and compare with executed local predictions.

Credentials are loaded from GROQ_API_KEY or an ignored local .env file. Raw
responses and usage are retained. Successful rows can be resumed after interruption.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import time
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from scripts.compare_models import compare
from scripts.evaluate_m10_local_models import parse_output, prompt, read_rows

API_URL = "https://api.groq.com/openai/v1/chat/completions"


def api_key(env_file: Path) -> str:
    value = os.getenv("GROQ_API_KEY", "").strip()
    if not value and env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            name, separator, candidate = line.partition("=")
            if separator and name.strip() == "GROQ_API_KEY":
                value = candidate.strip().strip("\"'")
                break
    if not value:
        raise ValueError("Save GROQ_API_KEY in the ignored .env file or environment first")
    return value


def capture(row: dict[str, Any], model: str, key: str) -> dict[str, Any]:
    # Match the local evaluation instruction and evidence payload. Only the
    # provider transport changes to its chat-completion API.
    text = prompt(row).removeprefix("<|user|>").removesuffix("\n<|assistant|>")
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": text}],
        "temperature": 0,
        # Reasoning tokens share this budget; the local non-reasoning model used 96.
        "max_tokens": 1024,
    }
    if model.startswith("openai/gpt-oss-"):
        payload["reasoning_effort"] = "low"
    request = Request(
        API_URL,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        method="POST",
    )
    started = time.perf_counter()
    for attempt in range(5):
        try:
            with urlopen(request, timeout=60) as response:  # noqa: S310
                envelope = json.load(response)
            break
        except HTTPError as exc:
            if exc.code not in {429, 500, 502, 503, 504} or attempt == 4:
                # Never print request headers or the provider's response body.
                raise RuntimeError(f"Hosted request failed with HTTP {exc.code}") from None
            delay = min(60, 5 * 2**attempt)
            time.sleep(delay)
    raw = envelope["choices"][0]["message"]["content"] or ""
    parsed = parse_output(raw)
    score = None
    citations: list[str] = []
    valid = False
    if parsed is not None:
        try:
            score = float(parsed["score"])
            raw_ids = parsed.get("evidence_ids", [])
            if isinstance(raw_ids, list):
                citations = [str(item) for item in raw_ids]
            # Same score/citation checks used for the existing local evaluation.
            valid = math.isfinite(score) and 0 <= score <= 5 and bool(citations)
        except (KeyError, ValueError, TypeError):
            pass
    return {
        "case_id": f"{row['idea_id']}::{row['dimension']}",
        "model": "hosted",
        "provider": "groq",
        "provider_model": envelope.get("model", model),
        "provider_request_id": envelope.get("id"),
        "expected_score": row["score"],
        "predicted_score": score,
        "json_valid": valid,
        "evidence_ids": row["evidence_ids"],
        "expected_evidence_ids": row["evidence_ids"],
        "predicted_evidence_ids": citations,
        "latency_ms": round((time.perf_counter() - started) * 1000, 4),
        "cost_usd": 0.0,
        "cost_basis": "Groq free plan; no paid tier authorized; electricity excluded",
        "raw_output": raw,
        "usage": envelope.get("usage", {}),
        "prompt_sha256": hashlib.sha256(text.encode()).hexdigest(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--local-rows", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    parser.add_argument("--model", default="openai/gpt-oss-20b")
    parser.add_argument("--interval", type=float, default=12.0)
    args = parser.parse_args()
    key = api_key(args.env_file)
    held_out = read_rows(args.dataset, None)
    local_rows = [
        json.loads(line)
        for line in args.local_rows.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    provenance = {
        "dataset_sha256": hashlib.sha256(args.dataset.read_bytes()).hexdigest(),
        "local_predictions_sha256": hashlib.sha256(args.local_rows.read_bytes()).hexdigest(),
        "model": args.model,
        "hosted_token_budget": 1024,
        "local_token_budget": 96,
    }
    provenance_path = args.output_dir / "run_provenance.json"
    if provenance_path.exists():
        if json.loads(provenance_path.read_text()) != provenance:
            raise ValueError("Resume inputs changed; choose a new output directory")
    else:
        provenance_path.write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    hosted_path = args.output_dir / "hosted_predictions.jsonl"
    hosted = (
        [json.loads(line) for line in hosted_path.read_text().splitlines() if line.strip()]
        if hosted_path.exists()
        else []
    )
    done = {row["case_id"] for row in hosted}
    with hosted_path.open("a", encoding="utf-8") as handle:
        for index, row in enumerate(held_out, 1):
            case_id = f"{row['idea_id']}::{row['dimension']}"
            if case_id in done:
                continue
            result = capture(row, args.model, key)
            hosted.append(result)
            handle.write(json.dumps(result, sort_keys=True) + "\n")
            handle.flush()
            print(f"Hosted {index}/{len(held_out)}", flush=True)
            time.sleep(max(0, args.interval))
    combined = local_rows + hosted
    report = compare(combined)
    report["metric_limitations"] = [
        "JSON validity measures parseable JSON with a numeric score and citations, not full schema",
        "Local cost excludes electricity/hardware; hosted cost assumes the free plan",
        "60 reference labels are human-accepted keyword drafts; 240 training rows are weak labels",
        "Hosted reasoning model has a 1024-token budget; local non-reasoning model used 96",
    ]
    (args.output_dir / "comparison_rows.jsonl").write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in combined), encoding="utf-8"
    )
    (args.output_dir / "comparison.json").write_text(
        json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report["metrics"], sort_keys=True))
    if not report["comparison_complete"]:
        raise SystemExit("Incomplete or inconsistent comparison rows")


if __name__ == "__main__":
    main()
