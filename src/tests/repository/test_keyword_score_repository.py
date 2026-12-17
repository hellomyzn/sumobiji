import json
from datetime import date

from model.keyword_stat import KeywordStat
from repository.keyword_score_repository import KeywordScoreRepository


def test_append_daily_result_creates_snapshot_files(tmp_path):
    repo = KeywordScoreRepository(str(tmp_path))
    stats = [KeywordStat(keyword="kw1", hit_count=3, noise_rate=0.2, idea_link_score=10.0)]

    repo.append_daily_result(date(2026, 12, 17), stats)

    snapshot = json.loads((tmp_path / "keyword_analysis" / "2026-12-17.json").read_text())
    assert snapshot[0]["keyword"] == "kw1"
    assert (tmp_path / "keyword_analysis" / "2026-12-17.md").exists()


def test_append_daily_result_accumulates_across_days(tmp_path):
    repo = KeywordScoreRepository(str(tmp_path))
    repo.append_daily_result(
        date(2026, 12, 17), [KeywordStat(keyword="kw1", hit_count=3, noise_rate=0.2, idea_link_score=10.0)]
    )
    repo.append_daily_result(
        date(2026, 12, 18), [KeywordStat(keyword="kw1", hit_count=5, noise_rate=0.6, idea_link_score=0.0)]
    )

    cumulative = json.loads((tmp_path / "keyword_analysis" / "keyword_scores.json").read_text())

    assert len(cumulative["kw1"]) == 2
    assert cumulative["kw1"][0]["date"] == "2026-12-17"
    assert cumulative["kw1"][1]["date"] == "2026-12-18"
