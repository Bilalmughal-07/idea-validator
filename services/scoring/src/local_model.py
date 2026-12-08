"""Optional local LoRA scorer for the M10 model-serving boundary."""

from __future__ import annotations

import json
import os
from contextvars import ContextVar
from pathlib import Path
from typing import Any

from schemas import DimensionName, DimensionScore

from .prompts import LOCAL_DIMENSION_PROMPT
from .scorer import ScoringRequest, ScoringResponse

_token_usage: ContextVar[list[int] | None] = ContextVar("local_scorer_token_usage", default=None)

class LocalScorerError(RuntimeError):
    """The local fine-tuned model could not produce a safe response."""


def _extract_json(raw: str) -> dict[str, Any]:
    candidate = raw.strip()
    if candidate.startswith("```"):
        candidate = candidate.strip("`")
        if candidate.startswith("json"):
            candidate = candidate[4:].lstrip()
    try:
        value = json.loads(candidate)
    except json.JSONDecodeError:
        start = candidate.find("{")
        if start < 0:
            raise LocalScorerError("fine-tuned model did not return JSON") from None
        try:
            value, _ = json.JSONDecoder().raw_decode(candidate[start:])
        except json.JSONDecodeError as exc:
            raise LocalScorerError("fine-tuned model returned invalid JSON") from exc
    if not isinstance(value, dict):
        raise LocalScorerError("fine-tuned model JSON must be an object")
    return value


def parse_model_output(raw: str, request: ScoringRequest) -> ScoringResponse:
    """Validate model JSON and enforce request identity and citation boundaries."""

    payload = _extract_json(raw)
    payload.setdefault("idea_id", request.idea_id)
    payload.setdefault("run_id", request.run_id)
    payload.setdefault(
        "rubric_versions",
        {"m10-lora": request.rubric_version},
    )
    try:
        response = ScoringResponse.model_validate(payload)
    except ValueError as exc:
        raise LocalScorerError("fine-tuned model JSON failed the scoring schema") from exc
    if response.idea_id != request.idea_id or response.run_id != request.run_id:
        raise LocalScorerError("fine-tuned model changed request identity")
    scored = {score.dimension for score in response.scores}
    abstained = set(response.abstained_dimensions)
    if scored & abstained or scored | abstained != set(DimensionName):
        raise LocalScorerError("fine-tuned model must account for all six dimensions")
    allowed_evidence = {item.evidence_id for item in request.evidence}
    if any(not allowed_evidence.issuperset(score.evidence_ids) for score in response.scores):
        raise LocalScorerError("fine-tuned model cited evidence outside the request")
    return response.model_copy(update={"backend": "fine-tuned-lora@m10", "fallback_used": False})


def build_prompt(request: ScoringRequest) -> str:
    evidence = [
        {"evidence_id": item.evidence_id, "quote": item.quote}
        for item in request.evidence
    ]
    return (
        "Return JSON only. Produce six dimension entries or explicit abstentions. "
        "Every score must cite only supplied evidence IDs; do not determine a final verdict.\n"
        + json.dumps(
            {
                "idea_id": request.idea_id,
                "run_id": request.run_id,
                "idea": request.idea,
                "evidence": evidence,
                "rubric_version": request.rubric_version,
            },
            sort_keys=True,
        )
    )


class LocalFineTunedBackend:
    """Load a merged model or adapter and retry invalid output exactly once."""

    name = "fine-tuned-lora@m10"

    def __init__(
        self,
        model_path: str,
        *,
        base_model: str = "TinyLlama/TinyLlama-1.1B-Chat-v1.0",
        max_new_tokens: int = 512,
    ) -> None:
        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer
        except ImportError as exc:
            raise LocalScorerError(
                "local M10 serving dependencies are not installed; install requirements-ml.txt"
            ) from exc

        path = Path(model_path)
        if not path.exists():
            raise LocalScorerError(f"M10 model path does not exist: {model_path}")
        self._torch = torch
        self._tokenizer = AutoTokenizer.from_pretrained(str(path), use_fast=True)
        if self._tokenizer.pad_token is None:
            self._tokenizer.pad_token = self._tokenizer.eos_token
        self._tokenizer.padding_side = "left"
        model_source = base_model if (path / "adapter_config.json").exists() else str(path)
        dtype_name = os.getenv("M10_TORCH_DTYPE", "float32").strip().lower()
        dtype = getattr(torch, dtype_name, None)
        if dtype is None or not dtype_name.startswith("float"):
            raise LocalScorerError(
                "M10_TORCH_DTYPE must be a torch floating-point dtype such as float32 or float16"
            )
        load_kwargs: dict[str, Any] = {"torch_dtype": dtype}
        quantization = os.getenv("M10_QUANTIZATION", "").strip().lower()
        if quantization not in {"", "4bit"}:
            raise LocalScorerError("M10_QUANTIZATION must be empty or 4bit")
        if quantization == "4bit":
            if not torch.cuda.is_available():
                raise LocalScorerError("M10_QUANTIZATION=4bit requires CUDA")
            from transformers import BitsAndBytesConfig

            load_kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_compute_dtype=torch.float16,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True,
            )
            load_kwargs["device_map"] = {"": "cuda"}
        if os.getenv("M10_LOW_CPU_MEM_USAGE", "false").strip().lower() in {
            "1",
            "true",
            "yes",
        }:
            load_kwargs["low_cpu_mem_usage"] = True
        model = AutoModelForCausalLM.from_pretrained(model_source, **load_kwargs)
        if model_source == base_model:
            from peft import PeftModel

            model = PeftModel.from_pretrained(model, str(path))
        requested_device = os.getenv("M10_TORCH_DEVICE", "auto").strip().lower()
        if requested_device == "auto":
            requested_device = "cuda" if torch.cuda.is_available() else "cpu"
        if requested_device == "cuda" and not torch.cuda.is_available():
            raise LocalScorerError("M10_TORCH_DEVICE=cuda but CUDA is unavailable")
        if requested_device not in {"cpu", "cuda"}:
            raise LocalScorerError("M10_TORCH_DEVICE must be auto, cpu, or cuda")
        self._device = torch.device(requested_device)
        if quantization != "4bit":
            model = model.to(self._device)
        self._model = model.eval()
        self._max_new_tokens = max_new_tokens
        self._batch = os.getenv("M10_BATCH_DIMENSIONS", "0") == "1"

    def score(self, request: ScoringRequest) -> ScoringResponse:
        usage = [0, 0]
        token = _token_usage.set(usage)
        try:
            response = self._score_dimensions(request)
        finally:
            _token_usage.reset(token)
        return response.model_copy(update={
            "prompt_version": LOCAL_DIMENSION_PROMPT[0],
            "tokens_in": usage[0], "tokens_out": usage[1],
        })

    def _score_dimensions(self, request: ScoringRequest) -> ScoringResponse:
        scores: list[DimensionScore] = []
        dimensions = list(DimensionName) if request.evidence else []
        initial: list[str | None] = [None] * len(dimensions)
        if dimensions and getattr(self, "_batch", False):
            initial = list(self._generate_many([
                self._dimension_prompt(request, dimension, index)[0]
                for index, dimension in enumerate(dimensions)
            ]))
        for index, (dimension, raw) in enumerate(zip(dimensions, initial, strict=True)):
            scores.append(self._dimension_score(request, dimension, index, initial_raw=raw))
        return ScoringResponse(
            idea_id=request.idea_id, run_id=request.run_id, scores=scores,
            abstained_dimensions=[] if scores else list(DimensionName),
            abstention_reason=None if scores else "No citable evidence supplied.",
            rubric_versions={"m10-lora": request.rubric_version}, backend=self.name,
        )

    @staticmethod
    def _dimension_prompt(
        request: ScoringRequest, dimension: DimensionName, index: int,
    ) -> tuple[str, list[str]]:
        # The adapter was trained on one short evidence excerpt per dimension. Rotate through
        # the ranked evidence so different dimensions can cite different public sources.
        evidence = request.evidence[index % len(request.evidence)]
        ids = [evidence.evidence_id]
        payload = {
            "idea": request.idea[:400], "dimension": dimension.value,
            "evidence": evidence.quote[:240], "evidence_ids": ids,
        }
        prompt = f"{LOCAL_DIMENSION_PROMPT[1]}{json.dumps(payload, sort_keys=True)}\n<|assistant|>"
        return prompt, ids

    def _dimension_score(
        self, request: ScoringRequest, dimension: DimensionName, index: int = 0,
        *, initial_raw: str | None = None,
    ) -> DimensionScore:
        prompt, ids = self._dimension_prompt(request, dimension, index)
        last_error: Exception | None = None
        last_raw = ""
        for attempt in range(2):
            try:
                raw = initial_raw if attempt == 0 and initial_raw is not None else (
                    self._generate(prompt)
                )
                last_raw = raw
                fields = _extract_json(raw)
                fields.update(rubric_version=request.rubric_version, model=self.name)
                score = DimensionScore.model_validate(fields)
                if score.dimension != dimension or not set(ids).issuperset(score.evidence_ids):
                    raise LocalScorerError("unexpected dimension or evidence ID")
                return score
            except (LocalScorerError, ValueError, RuntimeError) as exc:
                last_error = exc
        detail = str(last_error) if last_error else "unknown generation error"
        if os.getenv("M10_DEBUG_GENERATION", "").strip().lower() in {"1", "true", "yes"}:
            detail = f"{detail}; raw={last_raw[:500]!r}"
        raise LocalScorerError(
            f"fine-tuned model failed twice; caller must use fallback: {detail}"
        ) from last_error

    def _generate(self, prompt: str) -> str:
        return self._generate_many([prompt])[0]

    def _generate_many(self, prompts: list[str]) -> list[str]:
        inputs = self._tokenizer(prompts, padding=True, return_tensors="pt")
        inputs = {key: value.to(self._device) for key, value in inputs.items()}
        with self._torch.no_grad():
            output = self._model.generate(
                **inputs,
                do_sample=False,
                max_new_tokens=self._max_new_tokens,
                pad_token_id=self._tokenizer.pad_token_id,
                stop_strings=["}"],
                tokenizer=self._tokenizer,
            )
        prompt_length = inputs["input_ids"].shape[1]
        generated = output[:, prompt_length:]
        usage = _token_usage.get()
        if usage is not None:
            usage[0] += int(inputs["attention_mask"].sum().item())
            for row in generated.tolist():
                pad = self._tokenizer.pad_token_id
                count = row.index(pad) if pad in row else len(row)
                if count < len(row) and pad == self._tokenizer.eos_token_id:
                    count += 1
                usage[1] += count
        return [
            str(value) for value in self._tokenizer.batch_decode(
                generated, skip_special_tokens=True,
            )
        ]


__all__ = [
    "LocalFineTunedBackend",
    "LocalScorerError",
    "build_prompt",
    "parse_model_output",
]
