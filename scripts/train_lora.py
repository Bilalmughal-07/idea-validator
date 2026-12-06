"""Train the optional M10 LoRA/QLoRA scorer.

This command fails closed until the dataset audit proves that the real, evidence-backed dataset has
at least 300 examples and 60 explicit hand checks. It never turns synthetic starter records into
training evidence.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, cast

MIN_MODEL_PARAMETERS = 1_000_000_000
MAX_MODEL_PARAMETERS = 3_000_000_000


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError(f"{path} must contain JSON objects")
            rows.append(value)
    return rows


def build_training_text(row: dict[str, Any]) -> str:
    """Render one evidence-backed example as a causal-LM instruction pair."""

    request = {
        "idea": row["idea"],
        "dimension": row["dimension"],
        "evidence": row["evidence"],
        "evidence_ids": row["evidence_ids"],
    }
    answer = {
        "dimension": row["dimension"],
        "score": row["score"],
        "confidence": row.get("confidence", 0.5),
        "evidence_ids": row["evidence_ids"],
        "reason": row.get("reason", "Evidence-backed training label."),
    }
    return (
        "<|user|>Return JSON only. Score the requested dimension from 0 to 5 and cite only "
        "the supplied evidence IDs.\n"
        f"{json.dumps(request, sort_keys=True)}\n"
        "<|assistant|>"
        f"{json.dumps(answer, sort_keys=True)}"
    )


def require_training_ready(audit_path: Path) -> dict[str, Any]:
    audit_value = json.loads(audit_path.read_text(encoding="utf-8"))
    if not isinstance(audit_value, dict):
        raise ValueError(f"{audit_path} must contain a JSON object")
    audit = cast(dict[str, Any], audit_value)
    if not audit.get("ready_for_training", False):
        raise RuntimeError(
            "M10 dataset gate is not satisfied; provide real evidence-backed labels and "
            "60 explicit hand checks before training"
        )
    return audit


def train(
    *,
    dataset_path: Path,
    audit_path: Path,
    output_dir: Path,
    base_model: str,
    lora_rank: int,
    learning_rate: float,
    epochs: float,
    batch_size: int,
    max_length: int,
    qlora: bool,
) -> dict[str, Any]:
    audit = require_training_ready(audit_path)
    rows = _read_jsonl(dataset_path)
    if not rows:
        raise RuntimeError("training dataset is empty")

    try:
        import torch
        from datasets import Dataset
        from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
        from transformers import (
            AutoModelForCausalLM,
            AutoTokenizer,
            BitsAndBytesConfig,
            DataCollatorForLanguageModeling,
            Trainer,
            TrainingArguments,
        )
    except ImportError as exc:
        raise RuntimeError(
            "M10 training dependencies are not installed; install requirements-ml.txt"
        ) from exc

    texts = [{"text": build_training_text(row)} for row in rows]
    dataset = Dataset.from_list(texts)
    tokenizer = AutoTokenizer.from_pretrained(base_model, use_fast=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    def tokenize(batch: dict[str, list[str]]) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            tokenizer(batch["text"], truncation=True, max_length=max_length),
        )

    tokenized = dataset.map(tokenize, batched=True, remove_columns=["text"])
    train_rows = [index for index, row in enumerate(rows) if row.get("split") == "train"]
    validation_rows = [index for index, row in enumerate(rows) if row.get("split") == "validation"]
    if not train_rows or not validation_rows:
        raise RuntimeError("dataset must contain train and validation splits")
    train_set = tokenized.select(train_rows)
    validation_set = tokenized.select(validation_rows)

    model_kwargs: dict[str, Any] = {}
    if qlora:
        model_kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True,
        )
        model_kwargs["device_map"] = "auto"
    model = AutoModelForCausalLM.from_pretrained(base_model, **model_kwargs)
    parameter_count = int(model.num_parameters())
    if not MIN_MODEL_PARAMETERS <= parameter_count <= MAX_MODEL_PARAMETERS:
        raise RuntimeError(
            f"base model has {parameter_count} parameters; required range is 1B-3B"
        )
    if qlora:
        model = prepare_model_for_kbit_training(model)
    model = get_peft_model(
        model,
        LoraConfig(
            r=lora_rank,
            lora_alpha=lora_rank * 2,
            lora_dropout=0.05,
            bias="none",
            task_type="CAUSAL_LM",
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
        ),
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    arguments = TrainingArguments(
        output_dir=str(output_dir),
        learning_rate=learning_rate,
        num_train_epochs=epochs,
        per_device_train_batch_size=batch_size,
        per_device_eval_batch_size=batch_size,
        evaluation_strategy="epoch",
        save_strategy="epoch",
        logging_strategy="steps",
        logging_steps=10,
        report_to=[],
        fp16=bool(torch.cuda.is_available() and not qlora),
        remove_unused_columns=False,
    )
    trainer = Trainer(
        model=model,
        args=arguments,
        train_dataset=train_set,
        eval_dataset=validation_set,
        tokenizer=tokenizer,
        data_collator=DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False),
    )
    result = trainer.train()
    trainer.save_model(str(output_dir))
    tokenizer.save_pretrained(str(output_dir))

    manifest = {
        "format": "m10-lora-manifest@v1",
        "base_model": base_model,
        "parameter_count": parameter_count,
        "dataset_audit": audit,
        "hyperparameters": {
            "lora_rank": lora_rank,
            "learning_rate": learning_rate,
            "epochs": epochs,
            "batch_size": batch_size,
            "max_length": max_length,
            "qlora": qlora,
        },
        "device": "cuda" if torch.cuda.is_available() else "cpu",
        "train_metrics": result.metrics,
    }
    (output_dir / "training_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--base-model", default="TinyLlama/TinyLlama-1.1B-Chat-v1.0")
    parser.add_argument("--lora-rank", type=int, default=16)
    parser.add_argument("--learning-rate", type=float, default=2e-4)
    parser.add_argument("--epochs", type=float, default=3.0)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--max-length", type=int, default=1024)
    parser.add_argument("--qlora", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps(
            train(
                dataset_path=args.dataset,
                audit_path=args.audit,
                output_dir=args.output,
                base_model=args.base_model,
                lora_rank=args.lora_rank,
                learning_rate=args.learning_rate,
                epochs=args.epochs,
                batch_size=args.batch_size,
                max_length=args.max_length,
                qlora=args.qlora,
            ),
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
