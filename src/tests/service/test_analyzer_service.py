from model.post import CollectedPost
from service.analyzer_service import AnalyzerService


def _post() -> CollectedPost:
    return CollectedPost(
        id="p1", source="hackernews", text="so annoying", url="https://example.com", created_at="2026-12-17"
    )


def test_analyze_returns_empty_list_when_no_posts():
    service = AnalyzerService(api_key="dummy", model="dummy-model")
    assert service.analyze([]) == []


def test_parse_response_valid_json():
    service = AnalyzerService(api_key="dummy", model="dummy-model")
    text = (
        '[{"pain_point": ["p1", "p2"], "idea": "i", "validation_step": ["v1"], '
        '"source_urls": ["https://example.com"]}]'
    )

    ideas = service._parse_response(text)

    assert len(ideas) == 1
    assert ideas[0].pain_point == ["p1", "p2"]
    assert ideas[0].idea == "i"
    assert ideas[0].validation_step == ["v1"]
    assert ideas[0].source_urls == ["https://example.com"]


def test_parse_response_wraps_string_fields_as_single_item_list():
    service = AnalyzerService(api_key="dummy", model="dummy-model")
    text = '[{"pain_point": "p", "idea": "i", "validation_step": "v", "source_urls": []}]'

    ideas = service._parse_response(text)

    assert ideas[0].pain_point == ["p"]
    assert ideas[0].validation_step == ["v"]


def test_parse_response_strips_code_fence():
    service = AnalyzerService(api_key="dummy", model="dummy-model")
    text = '```json\n[{"pain_point": ["p"], "idea": "i", "validation_step": ["v"], "source_urls": []}]\n```'

    ideas = service._parse_response(text)

    assert len(ideas) == 1


def test_parse_response_invalid_json_returns_empty_list():
    service = AnalyzerService(api_key="dummy", model="dummy-model")

    ideas = service._parse_response("not json")

    assert ideas == []


def test_parse_response_skips_malformed_items():
    service = AnalyzerService(api_key="dummy", model="dummy-model")
    text = '[{"pain_point": "p"}]'

    ideas = service._parse_response(text)

    assert ideas == []


def test_parse_response_truncates_to_max_10_ideas():
    service = AnalyzerService(api_key="dummy", model="dummy-model")
    item = '{"pain_point": ["p"], "idea": "i", "validation_step": ["v"], "source_urls": []}'
    text = "[" + ", ".join([item] * 15) + "]"

    ideas = service._parse_response(text)

    assert len(ideas) == 10
