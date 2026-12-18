import pytest

from model.post import CollectedPost
from service.collector_service import CollectorService


class FakeSourceRepository:
    def __init__(self, posts: list[CollectedPost]) -> None:
        self._posts = posts

    def fetch(self) -> list[CollectedPost]:
        return self._posts


class FakeSeenPostRepository:
    def __init__(self, seen: dict[str, str] | None = None) -> None:
        self._seen = seen or {}
        self.pruned_sources: list[str] = []

    def has(self, source: str, post_id: str) -> bool:
        return post_id in self._seen

    def mark_seen(self, source: str, post_id: str, seen_date: str) -> None:
        self._seen[post_id] = seen_date

    def prune_old(self, source: str, days: int = 30) -> None:
        self.pruned_sources.append(source)


class FakeRawArchiveRepository:
    def __init__(self) -> None:
        self.appended: list[CollectedPost] = []

    def append(self, post: CollectedPost, today=None) -> None:
        self.appended.append(post)


def _post(post_id: str, source: str = "hackernews", matched_keywords: list[str] | None = None) -> CollectedPost:
    return CollectedPost(
        id=post_id,
        source=source,
        text="text",
        url="url",
        created_at="2026-12-17",
        matched_keywords=matched_keywords or [],
    )


@pytest.mark.parametrize(
    ("seen_ids", "expected_new_count"),
    [
        ({}, 2),
        ({"p1": "2026-12-16", "p2": "2026-12-16"}, 0),
        ({"p1": "2026-12-16"}, 1),
    ],
)
def test_collect_new_posts_filters_seen(seen_ids, expected_new_count, alert_notifier):
    repo = FakeSourceRepository([_post("p1"), _post("p2")])
    seen_repo = FakeSeenPostRepository(dict(seen_ids))
    raw_repo = FakeRawArchiveRepository()
    service = CollectorService([repo], seen_repo, raw_repo, alert_notifier)

    new_posts = service.collect_new_posts()

    assert len(new_posts) == expected_new_count


def test_collect_new_posts_dedupes_across_repositories(alert_notifier):
    repo_a = FakeSourceRepository([_post("p1")])
    repo_b = FakeSourceRepository([_post("p1")])
    seen_repo = FakeSeenPostRepository()
    raw_repo = FakeRawArchiveRepository()
    service = CollectorService([repo_a, repo_b], seen_repo, raw_repo, alert_notifier)

    new_posts = service.collect_new_posts()

    assert len(new_posts) == 1


def test_collect_new_posts_merges_matched_keywords_on_duplicate(alert_notifier):
    repo_a = FakeSourceRepository([_post("p1", matched_keywords=["kw1"])])
    repo_b = FakeSourceRepository([_post("p1", matched_keywords=["kw2"])])
    seen_repo = FakeSeenPostRepository()
    raw_repo = FakeRawArchiveRepository()
    service = CollectorService([repo_a, repo_b], seen_repo, raw_repo, alert_notifier)

    new_posts = service.collect_new_posts()

    assert new_posts[0].matched_keywords == ["kw1", "kw2"]


def test_collect_new_posts_continues_when_repository_raises(alert_notifier):
    class FailingRepository:
        def fetch(self) -> list[CollectedPost]:
            raise RuntimeError("boom")

    ok_repo = FakeSourceRepository([_post("p1")])
    seen_repo = FakeSeenPostRepository()
    raw_repo = FakeRawArchiveRepository()
    service = CollectorService([FailingRepository(), ok_repo], seen_repo, raw_repo, alert_notifier)

    new_posts = service.collect_new_posts()

    assert len(new_posts) == 1
    assert len(alert_notifier.step_failures) == 1
    assert alert_notifier.step_failures[0]["source"] == "FailingRepository"


def test_collect_new_posts_archives_new_posts(alert_notifier):
    repo = FakeSourceRepository([_post("p1")])
    seen_repo = FakeSeenPostRepository()
    raw_repo = FakeRawArchiveRepository()
    service = CollectorService([repo], seen_repo, raw_repo, alert_notifier)

    service.collect_new_posts()

    assert len(raw_repo.appended) == 1
