"""Evaluate base and fine-tuned M10 adapters on held-out corpus rows."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any


def read_rows(path: Path, limit: int | None) -> list[dict[str, Any]]:
    rows = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    held_out = [row for row in rows if row.get("split") in {"validation", "test"}]
    return held_out[:limit] if limit else held_out


def prompt(row: dict[str, Any]) -> str:
    request = {
        "idea": row["idea"],
        "dimension": row["dimension"],
        "evidence": row["evidence"],
        "evidence_ids": row["evidence_ids"],
    }
    return (
        "<|user|>Return JSON only. Score the requested dimension from 0 to 5 and cite only "
        f"the supplied evidence IDs.\n{json.dumps(request, sort_keys=True)}\n<|assistant|>"
    )


def parse_output(raw: str) -> dict[str, Any] | None:
    start = raw.find("{")
    if start < 0:
        return None
    try:
        value, _ = json.JSONDecoder().raw_decode(raw[start:])
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def score_rows(
    rows: list[dict[str, Any]],
    *,
    model_name: str,
    base_model: str,
    adapter: Path | None,
    max_new_tokens: int,
) -> list[dict[str, Any]]:
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(base_model, use_fast=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        base_model,
        torch_dtype=torch.float16,
        device_map="auto",
    )
    if adapter is not None:
        model = PeftModel.from_pretrained(model, str(adapter))
    model.eval()
    device = next(model.parameters()).device
    results: list[dict[str, Any]] = []
    for row in rows:
        started = time.perf_counter()
        encoded = tokenizer(prompt(row), return_tensors="pt")
        encoded = {key: value.to(device) for key, value in encoded.items()}
        with torch.no_grad():
            generated = model.generate(
                **encoded,
                do_sample=False,
                max_new_tokens=max_new_tokens,
                pad_token_id=tokenizer.pad_token_id,
            )
        prompt_length = encoded["input_ids"].shape[1]
        raw = tokenizer.decode(generated[0][prompt_length:], skip_special_tokens=True)
        parsed = parse_output(raw)
        predicted_score = None
        predicted_evidence_ids: list[str] = []
        json_valid = parsed is not None
        if parsed is not None:
            try:
                predicted_score = float(parsed["score"])
                predicted_evidence_ids = [str(value) for value in parsed.get("evidence_ids", [])]
                json_valid = 0 <= predicted_score <= 5 and bool(predicted_evidence_ids)
            except (KeyError, TypeError, ValueError):
                json_valid = False
        result: dict[str, Any] = {
            "case_id": f"{row['idea_id']}::{row['dimension']}",
            "model": model_name,
            "expected_score": row["score"],
            "predicted_score": predicted_score,
            "json_valid": json_valid,
            "evidence_ids": row["evidence_ids"],
            "expected_evidence_ids": row["evidence_ids"],
            "predicted_evidence_ids": predicted_evidence_ids,
            "latency_ms": round((time.perf_counter() - started) * 1000, 4),
            "cost_usd": 0.0,
            "raw_output": raw,
        }
        results.append(result)
    del model
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--base-model", required=True)
    parser.add_argument("--adapter", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=60)
    parser.add_argument("--max-new-tokens", type=int, default=96)
    args = parser.parse_args()
    rows = read_rows(args.dataset, args.limit)
    if not rows:
        raise SystemExit("no held-out rows found")
    base = score_rows(
        rows,
        model_name="base",
        base_model=args.base_model,
        adapter=None,
        max_new_tokens=args.max_new_tokens,
    )
    fine_tuned = score_rows(
        rows,
        model_name="fine_tuned",
        base_model=args.base_model,
        adapter=args.adapter,
        max_new_tokens=args.max_new_tokens,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as handle:
        for row in [*base, *fine_tuned]:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
    print(json.dumps({"held_out_rows": len(rows), "models": ["base", "fine_tuned"]}))


if __name__ == "__main__":
    main()
