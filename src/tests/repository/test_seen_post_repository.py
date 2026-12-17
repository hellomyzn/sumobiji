from datetime import date, timedelta

from repository.seen_post_repository import SeenPostRepository


def test_has_returns_false_for_unseen_post(tmp_path):
    repo = SeenPostRepository(str(tmp_path))
    assert repo.has("hackernews", "p1") is False


def test_mark_seen_then_has_returns_true(tmp_path):
    repo = SeenPostRepository(str(tmp_path))
    repo.mark_seen("hackernews", "p1", "2026-12-17")
    assert repo.has("hackernews", "p1") is True


def test_sources_are_isolated(tmp_path):
    repo = SeenPostRepository(str(tmp_path))
    repo.mark_seen("hackernews", "p1", "2026-12-17")
    assert repo.has("bluesky", "p1") is False


def test_prune_old_removes_entries_older_than_cutoff(tmp_path):
    repo = SeenPostRepository(str(tmp_path))
    old_date = (date.today() - timedelta(days=40)).isoformat()
    recent_date = (date.today() - timedelta(days=1)).isoformat()
    repo.mark_seen("hackernews", "old", old_date)
    repo.mark_seen("hackernews", "recent", recent_date)

    repo.prune_old("hackernews", days=30)

    assert repo.has("hackernews", "old") is False
    assert repo.has("hackernews", "recent") is True
