import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from config.settings import JST
from model.idea_review import IdeaReview


class ReviewArchiveRepository:
    def __init__(self, footprints_dir: str) -> None:
        self._reviewed_dir = Path(footprints_dir) / "reviewed"
        self._reviewed_dir.mkdir(parents=True, exist_ok=True)

    def save(self, reviews: list[IdeaReview], run_at: datetime | None = None) -> None:
        run_at = run_at or datetime.now(JST)
        payload = {
            "reviewed_at": run_at.isoformat(),
            "reviews": [
                {
                    "idea": review.idea,
                    "pain_point": review.pain_point,
                    "validation_step": review.validation_step,
                    "source_urls": review.source_urls,
                    "scores": asdict(review.scores),
                    "total_score": review.scores.total,
                    "verdict": review.verdict,
                    "reasoning": review.reasoning,
                    "reviewed_by": review.reviewed_by,
                }
                for review in reviews
            ],
        }
        self._path(run_at).write_text(json.dumps(payload, ensure_ascii=False, indent=2))

    def _path(self, run_at: datetime) -> Path:
        return self._reviewed_dir / f"{run_at.strftime('%Y-%m-%dT%H-%M-%S')}.json"
