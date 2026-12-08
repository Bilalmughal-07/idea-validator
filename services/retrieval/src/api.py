"""M6/M7 service health, search, and index status boundary."""

from __future__ import annotations

import json
import os
from datetime import date, datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

from .corpus import CorpusIndex
from .hybrid import RetrievalFilters
from .trends import TrendAnalyzer

app = FastAPI(title="Idea Validator Retrieval Service", version="m6-m7@v1")
CORPUS_INPUT_PATH = Path(
    os.getenv("CORPUS_INPUT_PATH", "/var/lib/idea-validator/corpus/cards.jsonl")
)
_vector_store_path = os.getenv("VECTOR_STORE_PATH", "").strip()
corpus_index = CorpusIndex(
    CORPUS_INPUT_PATH, vector_store=Path(_vector_store_path) if _vector_store_path else None,
)


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    top_k: int = Field(default=5, ge=1, le=50)
    sources: list[str] = Field(default_factory=list, max_length=10)
    niches: list[str] = Field(default_factory=list, max_length=20)
    start_date: date | None = None
    end_date: date | None = None
    retrieval_version: str = Field(
        default="v1", min_length=1, max_length=32, pattern=r"^[A-Za-z0-9._-]+$"
    )

    @field_validator("query")
    @classmethod
    def query_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("query must not be blank")
        return value


class IndexStatus(BaseModel):
    status: str
    snapshot: str | None = None
    reason: str | None = None
    error_type: str | None = None
    card_count: int = 0
    chunk_count: int = 0
    keyword_count: int = 0
    vector_count: int = 0
    vector_dimension: int = 0


class EvidenceResponse(BaseModel):
    evidence_id: str
    card_id: str
    source: str
    url: str
    text: str
    score: float
    lexical_score: float
    semantic_score: float
    published_at: datetime | None = None
    niche_tags: tuple[str, ...]


class SearchResponse(BaseModel):
    results: list[EvidenceResponse]
    count: int
    index: IndexStatus
    coverage_gaps: list[str] = Field(default_factory=list)


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": "retrieval", "status": "ok", "version": "m6-m7@v1"}


@app.get("/ready")
def ready() -> dict[str, str]:
    return {"service": "retrieval", "status": "ready", "version": "m6-m7@v1"}


@app.get("/index/status", response_model=IndexStatus)
def index_status() -> IndexStatus:
    return IndexStatus(**corpus_index.status())


@app.post("/search", response_model=SearchResponse)
def search(request: SearchRequest) -> SearchResponse:
    if request.start_date and request.end_date and request.start_date > request.end_date:
        raise HTTPException(status_code=422, detail="start_date must not be after end_date")
    try:
        retriever = corpus_index.get()
    except (FileNotFoundError, OSError):
        raise HTTPException(status_code=503, detail="retrieval index is unavailable") from None
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=503, detail="retrieval index is unavailable") from exc

    filters = RetrievalFilters(
        sources=frozenset(_normalize_values(request.sources)),
        niches=frozenset(_normalize_values(request.niches)),
        start_date=request.start_date,
        end_date=request.end_date,
    )
    hits = retriever.search(
        request.query,
        top_k=request.top_k,
        filters=filters,
        retrieval_version=request.retrieval_version,
    )
    results = [
        EvidenceResponse(
            evidence_id=hit.evidence_id,
            card_id=hit.card_id,
            source=hit.source,
            url=hit.url,
            text=hit.text,
            score=hit.score,
            lexical_score=hit.lexical_score,
            semantic_score=hit.semantic_score,
            published_at=hit.published_at,
            niche_tags=hit.niche_tags,
        )
        for hit in hits
    ]
    return SearchResponse(
        results=results,
        count=len(results),
        index=IndexStatus(**corpus_index.status()),
        coverage_gaps=TrendAnalyzer().coverage_gaps(
            list(retriever.store.cards.values()), request.query,
        ),
    )


def _normalize_values(values: list[str]) -> list[str]:
    return sorted({value.strip().casefold() for value in values if value.strip()})
