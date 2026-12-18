from model.idea import BusinessIdea
from model.post import CollectedPost
from service.review_service import ReviewService


def _idea() -> BusinessIdea:
    return BusinessIdea(
        pain_point=["pain"],
        idea="idea name",
        validation_step=["step"],
        source_urls=["https://example.com/1"],
    )


def _post() -> CollectedPost:
    return CollectedPost(
        id="p1",
        source="hackernews",
        text="post text",
        url="https://example.com/1",
        created_at="2026-12-17",
    )


def test_review_returns_empty_list_when_no_ideas(alert_notifier):
    service = ReviewService(api_key="dummy", model="dummy-model", alert_notifier=alert_notifier)
    assert service.review([], [_post()]) == []


def test_parse_response_valid_json(alert_notifier):
    service = ReviewService(api_key="dummy", model="dummy-model", alert_notifier=alert_notifier)
    idea = _idea()
    text = (
        '[{"idea": "idea name", '
        '"scores": {"trend_fit": 4, "feasibility": 3, "demand_evidence": 5, "differentiation": 2}, '
        '"verdict": "pursue", "reasoning": "good signal"}]'
    )

    reviews = service._parse_response(text, [idea])

    assert len(reviews) == 1
    review = reviews[0]
    assert review.idea == "idea name"
    assert review.scores.total == 14
    assert review.verdict == "pursue"
    assert review.reviewed_by == "gemini"
    assert review.source_urls == idea.source_urls


def test_parse_response_skips_unknown_idea(alert_notifier):
    service = ReviewService(api_key="dummy", model="dummy-model", alert_notifier=alert_notifier)
    text = (
        '[{"idea": "unknown idea", '
        '"scores": {"trend_fit": 1, "feasibility": 1, "demand_evidence": 1, "differentiation": 1}, '
        '"verdict": "drop", "reasoning": "n/a"}]'
    )

    reviews = service._parse_response(text, [_idea()])

    assert reviews == []


def test_parse_response_invalid_json_returns_empty_list(alert_notifier):
    service = ReviewService(api_key="dummy", model="dummy-model", alert_notifier=alert_notifier)

    reviews = service._parse_response("not json", [_idea()])

    assert reviews == []


def test_parse_response_skips_malformed_items(alert_notifier):
    service = ReviewService(api_key="dummy", model="dummy-model", alert_notifier=alert_notifier)
    text = '[{"idea": "idea name"}]'

    reviews = service._parse_response(text, [_idea()])

    assert reviews == []
