from datetime import date, datetime

from model.idea import BusinessIdea
from model.idea_review import IdeaReview, ReviewScores
from model.keyword_stat import KeywordStat
from model.keyword_tuning_result import KeywordTuningResult, RemoveCandidate
from service.notify_service import NotifyService


def test_build_discord_messages_returns_header_plus_one_per_idea():
    service = NotifyService()
    ideas = [
        BusinessIdea(
            pain_point=["pain 1", "pain 2"],
            idea="idea name",
            validation_step=["step 1"],
            source_urls=["https://example.com"],
        )
    ]

    messages = service.build_discord_messages(ideas, datetime(2026, 12, 17, 9, 30), {"hackernews": 2})

    assert len(messages) == 2
    header = messages[0]["content"]
    assert "2026-12-17 09:30" in header
    assert "hackernews: 2件" in header

    idea_message = messages[1]["content"]
    assert idea_message.startswith("# 💡 idea name")
    assert "### 課題" in idea_message
    assert "- pain 1" in idea_message
    assert "- pain 2" in idea_message
    assert "### 初期検証方法" in idea_message
    assert "- step 1" in idea_message
    assert "- https://example.com" in idea_message


def test_build_discord_messages_handles_no_source_urls():
    service = NotifyService()
    ideas = [BusinessIdea(pain_point=["pain"], idea="idea", validation_step=["step"], source_urls=[])]

    messages = service.build_discord_messages(ideas, datetime(2026, 12, 17, 9, 30), {})

    assert "なし" in messages[1]["content"]


def test_build_discord_messages_returns_one_message_per_idea():
    service = NotifyService()
    ideas = [
        BusinessIdea(pain_point=["a"], idea="idea 1", validation_step=["b"], source_urls=[]),
        BusinessIdea(pain_point=["c"], idea="idea 2", validation_step=["d"], source_urls=[]),
    ]

    messages = service.build_discord_messages(ideas, datetime(2026, 12, 17, 9, 30), {})

    assert len(messages) == 3
    assert messages[1]["content"].startswith("# 💡 idea 1")
    assert messages[2]["content"].startswith("# 💡 idea 2")


def test_build_review_messages_ranks_by_total_score_descending():
    service = NotifyService()
    low = IdeaReview(
        idea="low",
        pain_point=["p"],
        validation_step=["s"],
        source_urls=[],
        scores=ReviewScores(trend_fit=1, feasibility=1, demand_evidence=1, differentiation=1),
        verdict="drop",
        reasoning="weak",
    )
    high = IdeaReview(
        idea="high",
        pain_point=["p"],
        validation_step=["s"],
        source_urls=["https://example.com"],
        scores=ReviewScores(trend_fit=5, feasibility=4, demand_evidence=5, differentiation=4),
        verdict="pursue",
        reasoning="strong",
    )

    messages = service.build_review_messages([low, high], datetime(2026, 12, 17, 9, 30))

    assert len(messages) == 3
    assert "2026-12-17 09:30" in messages[0]["content"]
    assert "high" in messages[1]["content"]
    assert "[18/20]" in messages[1]["content"]
    assert "pursue" in messages[1]["content"]
    assert "low" in messages[2]["content"]


def test_build_keyword_messages_separates_warning_and_healthy():
    service = NotifyService()
    noisy = KeywordStat(keyword="noisy", hit_count=10, noise_rate=0.8, idea_link_score=0.0)
    good = KeywordStat(keyword="good", hit_count=2, noise_rate=0.0, idea_link_score=16.0)

    messages = service.build_keyword_messages([noisy, good], date(2026, 12, 17))

    assert len(messages) == 1
    content = messages[0]["content"]
    assert "2026-12-17" in content
    assert content.index("noisy") < content.index("### 良好")
    assert "good" in content


def test_build_keyword_messages_empty_stats_returns_no_messages():
    service = NotifyService()
    assert service.build_keyword_messages([], date(2026, 12, 17)) == []


def test_build_keyword_tuning_message_includes_issue_url_when_action_required():
    service = NotifyService()
    result = KeywordTuningResult(
        action_required=True,
        summary="要約",
        remove_candidates=[
            RemoveCandidate(
                keyword="k1", hit_count=1, noise_rate=1.0, idea_link_score=0.0,
                suggestion="削除", reason="r",
            )
        ],
        watch=[],
        keep=[],
    )

    messages = service.build_keyword_tuning_message(
        result, date(2026, 12, 11), date(2026, 12, 18), "https://github.com/x/y/issues/1"
    )

    assert len(messages) == 1
    content = messages[0]["content"]
    assert "週次キーワード評価" in content
    assert "https://github.com/x/y/issues/1" in content
    assert "要約" in content


def test_build_keyword_tuning_message_no_action_required():
    service = NotifyService()
    result = KeywordTuningResult(
        action_required=False, summary="対応不要", remove_candidates=[], watch=[], keep=[]
    )

    messages = service.build_keyword_tuning_message(
        result, date(2026, 12, 11), date(2026, 12, 18), None
    )

    assert "対応不要です" in messages[0]["content"]
