from __future__ import annotations

import json

from services.collection.src.connectors import GitHubConnector
from services.collection.src.metrics import CollectionMetrics
from services.collection.src.policy import ResponseCache, SourcePolicy


class FakeTransport:
    def __init__(self, response: str) -> None:
        self.response = response

    def get(self, url: str, *, headers: dict[str, str], timeout: float) -> str:
        assert headers["User-Agent"].startswith("idea-validator/")
        return self.response


def test_connector_metrics_record_network_success_and_cache_hit() -> None:
    metrics = CollectionMetrics()
    connector = GitHubConnector(
        policy=SourcePolicy(allowed_hosts=frozenset({"api.github.com"}), min_interval_seconds=0),
        transport=FakeTransport(json.dumps({"items": []})),
        cache=ResponseCache(),
        metrics=metrics,
    )

    connector.search_repositories("student", limit=1)
    connector.search_repositories("student", limit=1)
    report = metrics.as_dict(sources=["github"])

    assert report["requests"]["github"] == 2
    assert report["network_requests"]["github"] == 1
    assert report["cache_hits"]["github"] == 1
    assert report["successes"]["github"] == 1
