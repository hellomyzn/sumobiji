import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

from model.idea_review import IdeaReview


class ReviewArchiveRepository:
    def __init__(self, footprints_dir: str) -> None:
        self._reviewed_dir = Path(footprints_dir) / "reviewed"
        self._reviewed_dir.mkdir(parents=True, exist_ok=True)

    def exists(self, today: date) -> bool:
        return self._path(today).exists()

    def save(self, reviews: list[IdeaReview], today: date | None = None) -> None:
        today = today or date.today()
        payload = {
            "date": today.isoformat(),
            "reviewed_at": today.isoformat(),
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
        self._path(today).write_text(json.dumps(payload, ensure_ascii=False, indent=2))

    def _path(self, today: date) -> Path:
        return self._reviewed_dir / f"{today.isoformat()}.json"
