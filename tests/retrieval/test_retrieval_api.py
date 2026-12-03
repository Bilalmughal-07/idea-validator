from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

from services.retrieval.src import api
from services.retrieval.src.api import app
from services.retrieval.src.corpus import CorpusIndex


def write_fixture(path: Path) -> None:
    path.write_text(
        json.dumps(
            {
                "card_id": "ignored",
                "source": "fixture",
                "external_id": "1",
                "title": "Student education tool",
                "summary": "Student education planning",
                "url": "https://example.com/education",
                "text": "student education planning for a portfolio",
                "published_at": datetime(2026, 1, 10, tzinfo=UTC).isoformat(),
                "niche_tags": ["education"],
            }
        )
        + "\n",
        encoding="utf-8",
    )


def test_retrieval_service_health_boundary() -> None:
    client = TestClient(app)

    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/ready").json()["status"] == "ready"


def test_index_status_and_search_return_citations_and_filters(
    monkeypatch: object, tmp_path: Path
) -> None:
    snapshot = tmp_path / "cards.jsonl"
    write_fixture(snapshot)
    monkeypatch.setattr(api, "corpus_index", CorpusIndex(snapshot))
    client = TestClient(app)

    status = client.get("/index/status")
    response = client.post(
        "/search",
        json={"query": "student education", "sources": ["FIXTURE"], "niches": ["EDUCATION"]},
    )

    assert status.status_code == 200
    assert status.json()["status"] == "ready"
    assert status.json()["card_count"] == 1
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["results"][0]["evidence_id"].endswith(":c0")
    assert body["results"][0]["url"] == "https://example.com/education"
    assert body["results"][0]["source"] == "fixture"


def test_search_fails_closed_when_snapshot_is_missing(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setattr(api, "corpus_index", CorpusIndex(tmp_path / "missing.jsonl"))
    client = TestClient(app)

    status = client.get("/index/status")
    response = client.post("/search", json={"query": "anything"})

    assert status.json()["status"] == "unavailable"
    assert status.json()["reason"] == "snapshot_missing"
    assert response.status_code == 503


def test_search_does_not_cite_an_unrelated_hash_collision(
    monkeypatch: object, tmp_path: Path
) -> None:
    snapshot = tmp_path / "cards.jsonl"
    write_fixture(snapshot)
    index = CorpusIndex(snapshot)
    monkeypatch.setattr(api, "corpus_index", index)
    retriever = index.get()
    chunk_id = next(iter(retriever.store.chunks))
    query = "unmatched73"
    # This token shares a signed vector bucket with "planning" in the fixture.
    assert retriever.embedding_index.score(query, chunk_id) > 0
    assert retriever.keyword_index.candidates(query) == set()

    response = TestClient(app).post("/search", json={"query": query})

    assert response.status_code == 200
    assert response.json()["count"] == 0
    assert response.json()["results"] == []


def test_search_fails_closed_when_snapshot_is_invalid(monkeypatch: object, tmp_path: Path) -> None:
    snapshot = tmp_path / "invalid.jsonl"
    snapshot.write_text("{not-json}\n", encoding="utf-8")
    monkeypatch.setattr(api, "corpus_index", CorpusIndex(snapshot))
    client = TestClient(app)

    status = client.get("/index/status")
    response = client.post("/search", json={"query": "anything"})

    assert status.json()["status"] == "unavailable"
    assert status.json()["reason"] == "snapshot_invalid"
    assert response.status_code == 503


def test_search_rejects_invalid_date_range() -> None:
    client = TestClient(app)

    response = client.post(
        "/search", json={"query": "education", "start_date": "2026-02-01", "end_date": "2026-01-01"}
    )

    assert response.status_code == 422


def test_search_rejects_blank_query() -> None:
    client = TestClient(app)

    response = client.post("/search", json={"query": "   "})

    assert response.status_code == 422
