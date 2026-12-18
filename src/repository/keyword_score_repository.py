import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

from model.keyword_stat import KeywordStat


class KeywordScoreRepository:
    def __init__(self, footprints_dir: str) -> None:
        self._dir = Path(footprints_dir) / "keyword_analysis"
        self._dir.mkdir(parents=True, exist_ok=True)
        self._scores_path = self._dir / "keyword_scores.json"

    def append_daily_result(self, today: date, stats: list[KeywordStat]) -> None:
        self._save_snapshot(today, stats)
        self._append_cumulative(today, stats)

    def load_cumulative(self) -> dict[str, list[dict]]:
        return self._load_cumulative()

    def _save_snapshot(self, today: date, stats: list[KeywordStat]) -> None:
        payload = [asdict(stat) for stat in stats]
        (self._dir / f"{today.isoformat()}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2)
        )
        (self._dir / f"{today.isoformat()}.md").write_text(self._to_markdown(today, stats))

    def _append_cumulative(self, today: date, stats: list[KeywordStat]) -> None:
        cumulative = self._load_cumulative()
        for stat in stats:
            cumulative.setdefault(stat.keyword, []).append(
                {
                    "date": today.isoformat(),
                    "hit_count": stat.hit_count,
                    "noise_rate": stat.noise_rate,
                    "idea_link_score": stat.idea_link_score,
                }
            )
        self._scores_path.write_text(json.dumps(cumulative, ensure_ascii=False, indent=2))

    def _load_cumulative(self) -> dict[str, list[dict]]:
        if not self._scores_path.exists():
            return {}
        return json.loads(self._scores_path.read_text())

    def _to_markdown(self, today: date, stats: list[KeywordStat]) -> str:
        lines = [f"# キーワード評価 ({today.isoformat()})", ""]
        for stat in sorted(stats, key=lambda s: s.idea_link_score, reverse=True):
            lines.append(f"## {stat.keyword}")
            lines.append(f"- ヒット件数: {stat.hit_count}")
            lines.append(f"- ノイズ率: {stat.noise_rate:.0%}")
            lines.append(f"- アイデア紐付きスコア: {stat.idea_link_score:.1f}")
            lines.append("")
        return "\n".join(lines)
