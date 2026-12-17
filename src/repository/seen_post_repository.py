import json
from datetime import date, datetime, timedelta
from pathlib import Path


class SeenPostRepository:
    def __init__(self, footprints_dir: str) -> None:
        self._seen_dir = Path(footprints_dir) / "seen"
        self._seen_dir.mkdir(parents=True, exist_ok=True)

    def has(self, source: str, post_id: str) -> bool:
        return post_id in self._load(source)

    def mark_seen(self, source: str, post_id: str, seen_date: str) -> None:
        data = self._load(source)
        data[post_id] = seen_date
        self._save(source, data)

    def prune_old(self, source: str, days: int = 30) -> None:
        cutoff = date.today() - timedelta(days=days)
        data = self._load(source)
        pruned = {
            post_id: seen_date
            for post_id, seen_date in data.items()
            if _parse_date(seen_date) >= cutoff
        }
        self._save(source, pruned)

    def _path(self, source: str) -> Path:
        return self._seen_dir / f"{source}.json"

    def _load(self, source: str) -> dict[str, str]:
        path = self._path(source)
        if not path.exists():
            return {}
        return json.loads(path.read_text())

    def _save(self, source: str, data: dict[str, str]) -> None:
        self._path(source).write_text(json.dumps(data, ensure_ascii=False, indent=2))


def _parse_date(value: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return date.today()
