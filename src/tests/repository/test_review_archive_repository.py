from datetime import datetime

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


def test_save_writes_file_named_with_run_at(tmp_path):
    repo = ReviewArchiveRepository(str(tmp_path))
    run_at = datetime(2026, 12, 17, 9, 30, 15)

    repo.save([_review()], run_at)

    assert (tmp_path / "reviewed" / "2026-12-17T09-30-15.json").exists()


def test_save_two_runs_same_day_produce_separate_files(tmp_path):
    repo = ReviewArchiveRepository(str(tmp_path))

    repo.save([_review()], datetime(2026, 12, 17, 9, 0, 0))
    repo.save([_review()], datetime(2026, 12, 17, 15, 0, 0))

    reviewed_dir = tmp_path / "reviewed"
    assert (reviewed_dir / "2026-12-17T09-00-00.json").exists()
    assert (reviewed_dir / "2026-12-17T15-00-00.json").exists()
