from model.idea_review import IdeaReview, ReviewScores
from model.post import CollectedPost
from service.keyword_analysis_service import KeywordAnalysisService


def _post(post_id: str, url: str, matched_keywords: list[str]) -> CollectedPost:
    return CollectedPost(
        id=post_id,
        source="bluesky",
        text="some post text",
        url=url,
        created_at="2026-12-17",
        matched_keywords=matched_keywords,
    )


def _review(source_urls: list[str], total: int) -> IdeaReview:
    # total_score is derived from scores; distribute evenly across the 4 fields for simplicity
    base = total // 4
    remainder = total - base * 4
    return IdeaReview(
        idea="idea",
        pain_point=["p"],
        validation_step=["s"],
        source_urls=source_urls,
        scores=ReviewScores(
            trend_fit=base + remainder,
            feasibility=base,
            demand_evidence=base,
            differentiation=base,
        ),
        verdict="pursue",
        reasoning="r",
    )


def test_analyze_returns_empty_list_when_no_posts(alert_notifier):
    service = KeywordAnalysisService(api_key="dummy", model="dummy-model", alert_notifier=alert_notifier)
    assert service.analyze([], []) == []


def test_group_by_keyword_counts_hits(alert_notifier):
    service = KeywordAnalysisService(api_key="dummy", model="dummy-model", alert_notifier=alert_notifier)
    posts_by_keyword = service._group_by_keyword(
        [
            _post("p1", "https://example.com/1", ["kw1"]),
            _post("p2", "https://example.com/2", ["kw1", "kw2"]),
        ]
    )

    assert len(posts_by_keyword["kw1"]) == 2
    assert len(posts_by_keyword["kw2"]) == 1


def test_analyze_computes_idea_link_score_from_reviews(alert_notifier):
    service = KeywordAnalysisService(api_key="dummy", model="dummy-model", alert_notifier=alert_notifier)
    posts = [
        _post("p1", "https://example.com/1", ["kw1"]),
        _post("p2", "https://example.com/2", ["kw2"]),
    ]
    reviews = [_review(["https://example.com/1"], total=16)]

    service._estimate_noise_rates = lambda posts_by_keyword: {}  # type: ignore[method-assign]
    stats = service.analyze(posts, reviews)

    stats_by_keyword = {s.keyword: s for s in stats}
    assert stats_by_keyword["kw1"].idea_link_score == 16.0
    assert stats_by_keyword["kw2"].idea_link_score == 0.0


def test_parse_noise_rates_valid_json(alert_notifier):
    service = KeywordAnalysisService(api_key="dummy", model="dummy-model", alert_notifier=alert_notifier)
    text = '[{"keyword": "kw1", "classifications": ["relevant", "noise", "noise"]}]'

    noise_rates = service._parse_noise_rates(text)

    assert noise_rates["kw1"] == 2 / 3


def test_parse_noise_rates_invalid_json_returns_empty_dict(alert_notifier):
    service = KeywordAnalysisService(api_key="dummy", model="dummy-model", alert_notifier=alert_notifier)

    assert service._parse_noise_rates("not json") == {}
