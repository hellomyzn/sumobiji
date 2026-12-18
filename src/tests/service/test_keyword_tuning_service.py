from datetime import date

from model.keyword_tuning_result import KeywordTuningResult, RemoveCandidate, WatchKeyword
from service.keyword_tuning_service import KeywordTuningService


def test_parse_response_valid_json(alert_notifier):
    service = KeywordTuningService(api_key="dummy", model="dummy-model", alert_notifier=alert_notifier)
    text = """\
{
  "action_required": true,
  "summary": "ノイズが多いキーワードがあります",
  "remove_candidates": [
    {"keyword": "looking for a way to", "hit_count": 20, "noise_rate": 1.0, "idea_link_score": 0.0, "suggestion": "削除", "reason": "汎用的すぎる"}
  ],
  "watch": [{"keyword": "I wish there was", "reason": "データ変動が大きい"}],
  "keep": [{"keyword": "が不便", "noise_rate": 0.11}]
}
"""

    result = service._parse_response(text)

    assert result.action_required is True
    assert result.summary == "ノイズが多いキーワードがあります"
    assert len(result.remove_candidates) == 1
    assert result.remove_candidates[0].keyword == "looking for a way to"
    assert result.remove_candidates[0].suggestion == "削除"
    assert len(result.watch) == 1
    assert len(result.keep) == 1


def test_parse_response_strips_markdown_fence(alert_notifier):
    service = KeywordTuningService(api_key="dummy", model="dummy-model", alert_notifier=alert_notifier)
    text = (
        '```json\n{"action_required": false, "summary": "対応不要", '
        '"remove_candidates": [], "watch": [], "keep": []}\n```'
    )

    result = service._parse_response(text)

    assert result.action_required is False
    assert result.summary == "対応不要"


def test_parse_response_invalid_json_returns_fallback(alert_notifier):
    service = KeywordTuningService(api_key="dummy", model="dummy-model", alert_notifier=alert_notifier)

    result = service._parse_response("not json")

    assert result.action_required is False
    assert result.remove_candidates == []
    assert result.watch == []
    assert result.keep == []


def test_parse_response_malformed_item_returns_fallback(alert_notifier):
    service = KeywordTuningService(api_key="dummy", model="dummy-model", alert_notifier=alert_notifier)
    text = '{"action_required": true, "summary": "x", "remove_candidates": [{"keyword": "k"}], "watch": [], "keep": []}'

    result = service._parse_response(text)

    assert result.action_required is False


def test_build_issue_title_includes_period(alert_notifier):
    service = KeywordTuningService(api_key="dummy", model="dummy-model", alert_notifier=alert_notifier)

    title = service.build_issue_title(date(2026, 12, 11), date(2026, 12, 18))

    assert "2026-12-11" in title
    assert "2026-12-18" in title


def test_build_issue_body_includes_remove_rows_and_fallback_sections(alert_notifier):
    service = KeywordTuningService(api_key="dummy", model="dummy-model", alert_notifier=alert_notifier)
    result = KeywordTuningResult(
        action_required=True,
        summary="要約",
        remove_candidates=[
            RemoveCandidate(
                keyword="k1",
                hit_count=20,
                noise_rate=1.0,
                idea_link_score=0.0,
                suggestion="削除",
                reason="汎用的",
            )
        ],
        watch=[WatchKeyword(keyword="k2", reason="様子見")],
        keep=[],
    )

    body = service.build_issue_body(result, date(2026, 12, 11), date(2026, 12, 18))

    assert "k1" in body
    assert "削除" in body
    assert "k2" in body
    assert "- なし" in body  # keepが空
    assert "2026-12-11" in body and "2026-12-18" in body
