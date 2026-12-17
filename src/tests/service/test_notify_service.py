from datetime import date

from model.idea import BusinessIdea
from service.notify_service import NotifyService


def test_build_discord_payload_contains_idea_fields():
    service = NotifyService()
    ideas = [
        BusinessIdea(
            pain_point="pain",
            idea="idea name",
            validation_step="step",
            source_urls=["https://example.com"],
        )
    ]

    payload = service.build_discord_payload(ideas, date(2026, 12, 17), {"hackernews": 2})

    embed = payload["embeds"][0]
    assert "2026-12-17" in embed["title"]
    assert embed["fields"][0]["name"] == "idea name"
    assert "pain" in embed["fields"][0]["value"]
    assert "hackernews: 2件" in embed["footer"]["text"]


def test_build_discord_payload_handles_no_source_urls():
    service = NotifyService()
    ideas = [BusinessIdea(pain_point="pain", idea="idea", validation_step="step", source_urls=[])]

    payload = service.build_discord_payload(ideas, date(2026, 12, 17), {})

    assert "なし" in payload["embeds"][0]["fields"][0]["value"]
