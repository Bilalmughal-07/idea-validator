"""Opt-in hosted scoring through M5 with a fixed provider and bounded requests."""

from __future__ import annotations

import hmac
import json
import os
from threading import Lock
from time import monotonic
from typing import Annotated

import httpx
from fastapi import Header, HTTPException
from pydantic import TypeAdapter

from schemas import DimensionName, DimensionScore
from services.scoring.src.prompts import HOSTED_DIMENSIONS_PROMPT
from services.scoring.src.scorer import ScoringRequest, ScoringResponse

from .policy import sanitize_untrusted_text

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "openai/gpt-oss-20b"
_request_lock = Lock()
_next_available = 0.0


def hosted_score(
    payload: ScoringRequest, authorization: Annotated[str | None, Header()] = None,
) -> ScoringResponse:
    key = os.getenv("GROQ_API_KEY", "").strip()
    token = os.getenv("M10_HOSTED_SCORER_TOKEN", "").strip()
    if not key or not token:
        raise HTTPException(status_code=503, detail="hosted scoring is disabled")
    if not hmac.compare_digest((authorization or "").encode(), f"Bearer {token}".encode()):
        raise HTTPException(status_code=403, detail="hosted scoring is restricted")
    if not payload.evidence:
        return ScoringResponse(
            idea_id=payload.idea_id, run_id=payload.run_id, scores=[],
            abstained_dimensions=list(DimensionName), abstention_reason="No public evidence.",
            rubric_versions={"hosted-fallback": payload.rubric_version}, backend="groq@m10",
        )
    global _next_available
    with _request_lock:
        if monotonic() < _next_available:
            raise HTTPException(status_code=429, detail="hosted scoring is rate limited")
        _next_available = monotonic() + 5
    selected = payload.evidence[:5]
    evidence = [
        {"id": row.evidence_id, "excerpt": sanitize_untrusted_text(row.quote)[:240]}
        for row in selected
    ]
    prompt = {
        "idea": sanitize_untrusted_text(payload.idea)[:400],
        "constraints": {
            "available_hours": (
                payload.profile.hours_per_week * payload.profile.weeks_available
                * payload.profile.team_size
            ),
            "goal": payload.profile.goal,
            "compute": payload.profile.compute,
        },
        "dimensions": [dimension.value for dimension in DimensionName],
        "rubric_version": payload.rubric_version,
        "evidence": evidence,
    }
    ids = {row.evidence_id for row in selected}
    fields = {
        "score": {"type": "number"},
        "confidence": {"type": "number"},
        "reason": {"type": "string"},
        "evidence_ids": {"type": "array", "items": {"type": "string", "enum": sorted(ids)}},
    }
    dimensions = {
        dimension.value: {
            "type": "object", "properties": fields,
            "required": list(fields), "additionalProperties": False,
        }
        for dimension in DimensionName
    }
    try:
        with httpx.Client(timeout=15, trust_env=False, follow_redirects=False) as client:
            reference = client.post(
                GROQ_URL,
                headers={"authorization": f"Bearer {key}"},
                json={
                    "model": GROQ_MODEL, "temperature": 0, "max_completion_tokens": 1800,
                    "reasoning_effort": "low",
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": {
                            "name": "dimension_scores", "strict": True,
                            "schema": {
                                "type": "object", "required": ["scores"],
                                "additionalProperties": False,
                                "properties": {
                                    "scores": {
                                        "type": "object", "properties": dimensions,
                                        "required": list(dimensions), "additionalProperties": False,
                                    },
                                },
                            },
                        },
                    },
                    "messages": [
                        {"role": "system", "content": HOSTED_DIMENSIONS_PROMPT[1]},
                        {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
                    ],
                },
            ).raise_for_status()
        result = reference.json()
        content = result["choices"][0]["message"]["content"]
        usage = result.get("usage")
        raw_scores = TypeAdapter(dict[str, dict[str, object]]).validate_python(
            json.loads(content)["scores"],
        )
        scores = [
            DimensionScore.model_validate({
                **score, "dimension": dimension, "model": GROQ_MODEL,
                "rubric_version": payload.rubric_version,
            })
            for dimension, score in raw_scores.items()
        ]
        if len(scores) != 6 or {score.dimension for score in scores} != set(DimensionName):
            raise ValueError("hosted response has incomplete dimensions")
        if any(not ids.issuperset(score.evidence_ids) for score in scores):
            raise ValueError("hosted response cites unprovided evidence")
    except (httpx.HTTPError, ValueError, TypeError, KeyError, IndexError) as exc:
        raise HTTPException(
            status_code=502, detail="invalid or unavailable hosted scoring",
        ) from exc
    return ScoringResponse(
        idea_id=payload.idea_id, run_id=payload.run_id, scores=scores,
        rubric_versions={"hosted-fallback": payload.rubric_version}, backend=f"{GROQ_MODEL}@groq",
        prompt_version=HOSTED_DIMENSIONS_PROMPT[0],
        tokens_in=_usage_count(usage, "prompt_tokens"),
        tokens_out=_usage_count(usage, "completion_tokens"),
    )


def _usage_count(usage: object, key: str) -> int:
    value = usage.get(key) if isinstance(usage, dict) else None
    return value if type(value) is int and value >= 0 else 0
