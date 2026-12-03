from __future__ import annotations

import json
from dataclasses import dataclass, field

from services.collection.src.connectors import (
    DevToConnector,
    GitHubConnector,
    HackerNewsConnector,
)
from services.collection.src.policy import ResponseCache, SourcePolicy


@dataclass
class FakeTransport:
    responses: dict[str, str]
    requests: list[str] = field(default_factory=list)

    def get(self, url: str, *, headers: dict[str, str], timeout: float) -> str:
        self.requests.append(url)
        return self.responses[url]


def policy() -> SourcePolicy:
    return SourcePolicy(
        allowed_hosts=frozenset({"hacker-news.firebaseio.com", "api.github.com", "dev.to"}),
        min_interval_seconds=0,
    )


def test_hacker_news_connector_uses_official_api_and_cache() -> None:
    top = "https://hacker-news.firebaseio.com/v0/topstories.json"
    item = "https://hacker-news.firebaseio.com/v0/item/42.json"
    transport = FakeTransport(
        {
            top: json.dumps([42]),
            item: json.dumps(
                {
                    "id": 42,
                    "title": "Student pain",
                    "url": "https://example.com/story",
                    "text": "Evidence-backed story",
                    "time": 1_700_000_000,
                }
            ),
        }
    )
    connector = HackerNewsConnector(policy=policy(), transport=transport, cache=ResponseCache())

    first = connector.fetch_top(limit=1)
    second = connector.fetch_top(limit=1)

    assert first == second
    assert first[0].source == "hacker_news"
    assert first[0].external_id == "42"
    assert transport.requests == [top, item]


def test_github_and_devto_connectors_return_normalized_source_items() -> None:
    github_url = "https://api.github.com/search/repositories?q=student+pain"
    devto_url = "https://dev.to/api/articles?tag=education&per_page=1"
    transport = FakeTransport(
        {
            github_url: json.dumps(
                {
                    "items": [
                        {
                            "id": 1,
                            "full_name": "example/student-tool",
                            "html_url": "https://github.com/example/student-tool",
                            "description": "A student tool",
                        }
                    ]
                }
            ),
            devto_url: json.dumps(
                [
                    {
                        "id": 2,
                        "title": "Education idea",
                        "url": "https://dev.to/example/education-idea",
                        "description": "A useful idea",
                        "published_at": "2026-01-01T00:00:00Z",
                    }
                ]
            ),
        }
    )
    github = GitHubConnector(policy=policy(), transport=transport)
    devto = DevToConnector(policy=policy(), transport=transport)

    assert github.search_repositories("student pain", limit=1)[0].source == "github"
    assert devto.fetch_articles(tag="education", limit=1)[0].source == "dev_to"
