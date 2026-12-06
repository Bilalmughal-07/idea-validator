from __future__ import annotations

from datetime import UTC, datetime

from services.collection.src.connectors import SourceItem
from services.collection.src.ingestion import CardIngestionService
from services.retrieval.src.hybrid import HybridRetriever, RetrievalFilters


def build_store() -> CardIngestionService:
    service = CardIngestionService(chunk_size=1_000)
    service.ingest(
        [
            SourceItem(
                source="fixture",
                external_id="1",
                title="Student education tool",
                summary="Student education planning",
                url="https://example.com/education",
                text="student education planning for a portfolio",
                published_at=datetime(2026, 1, 10, tzinfo=UTC),
                niche_tags=("education",),
            ),
            SourceItem(
                source="other",
                external_id="2",
                title="Health appointment tool",
                summary="Health access",
                url="https://other.example/health",
                text="health appointment access",
                published_at=datetime(2026, 2, 10, tzinfo=UTC),
                niche_tags=("health",),
            ),
        ]
    )
    return service


def test_hybrid_retrieval_returns_citations_and_applies_filters() -> None:
    service = build_store()
    retriever = HybridRetriever(service.store)

    hits = retriever.search(
        "student education",
        top_k=3,
        filters=RetrievalFilters(sources=frozenset({"fixture"}), niches=frozenset({"education"})),
    )

    assert len(hits) == 1
    assert hits[0].evidence_id.endswith(":c0")
    assert hits[0].url == "https://example.com/education"
    assert "Student education tool" in hits[0].text
    assert hits[0].score > 0


def test_retrieval_version_and_date_filters_change_the_cache_key_and_results() -> None:
    service = build_store()
    retriever = HybridRetriever(service.store)
    first = retriever.search("health appointment", retrieval_version="v1")
    second = retriever.search("health appointment", retrieval_version="v2")
    filtered = retriever.search(
        "health appointment",
        filters=RetrievalFilters(start_date=datetime(2025, 1, 1).date()),
    )

    assert first == second
    assert filtered[0].source == "other"
    assert len(retriever.cache._values) == 3


def test_configured_semantic_scorer_can_retrieve_without_exact_term_overlap() -> None:
    class EducationScorer:
        def score(self, query: str, text: str) -> float:
            return 0.8 if query == "learning" and "education" in text else 0.0

    retriever = HybridRetriever(build_store().store, semantic_scorer=EducationScorer())

    hits = retriever.search("learning")

    assert len(hits) == 1
    assert hits[0].source == "fixture"
    assert hits[0].lexical_score == 0


def test_retrieval_builds_keyword_and_sparse_embedding_indexes() -> None:
    service = build_store()
    retriever = HybridRetriever(service.store)

    assert retriever.index_stats.card_count == 2
    assert retriever.index_stats.chunk_count == 2
    assert retriever.index_stats.keyword_count > 0
    assert retriever.index_stats.vector_count == 2
    assert retriever.index_stats.vector_dimension == 256

    service.ingest(
        [
            SourceItem(
                source="new",
                external_id="3",
                title="Climate planning",
                summary="Climate planning",
                url="https://new.example/climate",
                text="climate planning evidence",
            )
        ]
    )
    retriever.refresh_indexes()
    assert retriever.index_stats.card_count == 3
    assert retriever.index_stats.vector_count == 3
    assert retriever.search("climate planning")[0].source == "new"


def test_retrieval_top_k_covers_distinct_query_terms() -> None:
    service = CardIngestionService(chunk_size=1_000)
    service.ingest(
        [
            SourceItem(
                source="fixture",
                external_id="career",
                title="Career planning",
                summary="Career planning guidance",
                url="https://example.com/career",
                text="career planning guidance",
            ),
            SourceItem(
                source="fixture",
                external_id="skills",
                title="Skills portfolio",
                summary="Skills portfolio builder",
                url="https://example.com/skills",
                text="skills portfolio builder",
            ),
        ]
    )
    retriever = HybridRetriever(service.store)

    hits = retriever.search("career skills", top_k=2)

    text = " ".join(hit.text for hit in hits)
    assert "career" in text
    assert "skills" in text


def test_retrieval_top_k_covers_independent_sources() -> None:
    service = CardIngestionService(chunk_size=1_000)
    service.ingest(
        [
            SourceItem(
                source="hacker_news",
                external_id="hn-education",
                title="Education planning",
                summary="Education planning tool",
                url="https://news.example/education",
                text="education planning evidence",
            ),
            SourceItem(
                source="github",
                external_id="gh-education",
                title="Education planning",
                summary="Education planning tool",
                url="https://github.example/education",
                text="education planning evidence",
            ),
            SourceItem(
                source="dev_to",
                external_id="dev-education",
                title="Education planning",
                summary="Education planning tool",
                url="https://dev.example/education",
                text="education planning evidence",
            ),
        ]
    )
    retriever = HybridRetriever(service.store)

    hits = retriever.search("education planning", top_k=3)

    assert {hit.source for hit in hits} == {"hacker_news", "github", "dev_to"}


def test_retrieval_matches_common_inflections() -> None:
    service = CardIngestionService(chunk_size=1_000)
    service.ingest(
        [
            SourceItem(
                source="fixture",
                external_id="food",
                title="Food planning",
                summary="Food waste reduction",
                url="https://example.com/food",
                text="Food planning",
            ),
            SourceItem(
                source="fixture",
                external_id="creator",
                title="Creators analytics",
                summary="Audience analytics",
                url="https://example.com/creator",
                text="Audience analytics",
            ),
        ]
    )
    retriever = HybridRetriever(service.store)

    food_hits = retriever.search("food waste", top_k=2)
    creator_hits = retriever.search("creator analytics", top_k=2)

    assert "Food waste reduction" in " ".join(hit.text for hit in food_hits)
    assert "Creators analytics" in " ".join(hit.text for hit in creator_hits)
