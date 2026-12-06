"""Merge a trained PEFT adapter into an offline base model for serving."""

import argparse
from pathlib import Path


def main() -> None:
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--adapter", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() and any(args.output.iterdir()):
        parser.error("choose an empty output directory")

    base = AutoModelForCausalLM.from_pretrained(
        args.base, torch_dtype=torch.float16, local_files_only=True, low_cpu_mem_usage=True,
    )
    model = PeftModel.from_pretrained(base, args.adapter, local_files_only=True)
    model.merge_and_unload(safe_merge=True).save_pretrained(
        args.output, safe_serialization=True, max_shard_size="256MB",
    )
    AutoTokenizer.from_pretrained(args.adapter, local_files_only=True).save_pretrained(args.output)


if __name__ == "__main__":
    main()
