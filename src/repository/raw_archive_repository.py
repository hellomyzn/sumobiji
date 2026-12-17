import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

from model.post import CollectedPost


class RawArchiveRepository:
    def __init__(self, footprints_dir: str) -> None:
        self._raw_dir = Path(footprints_dir) / "raw"

    def append(self, post: CollectedPost, today: date | None = None) -> None:
        today = today or date.today()
        source_dir = self._raw_dir / post.source
        source_dir.mkdir(parents=True, exist_ok=True)
        path = source_dir / f"{today.isoformat()}.jsonl"
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(post), ensure_ascii=False) + "\n")
