from datetime import date

from model.idea_review import IdeaReview, ReviewScores
from repository.review_archive_repository import ReviewArchiveRepository


def _review() -> IdeaReview:
    return IdeaReview(
        idea="idea name",
        pain_point=["pain"],
        validation_step=["step"],
        source_urls=["https://example.com"],
        scores=ReviewScores(trend_fit=4, feasibility=3, demand_evidence=5, differentiation=2),
        verdict="pursue",
        reasoning="good signal",
    )


def test_exists_returns_false_when_not_saved(tmp_path):
    repo = ReviewArchiveRepository(str(tmp_path))
    assert repo.exists(date(2026, 12, 17)) is False


def test_save_then_exists_returns_true(tmp_path):
    repo = ReviewArchiveRepository(str(tmp_path))
    repo.save([_review()], date(2026, 12, 17))
    assert repo.exists(date(2026, 12, 17)) is True
