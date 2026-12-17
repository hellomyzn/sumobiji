from datetime import date

from model.idea import BusinessIdea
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

    messages = service.build_discord_messages(ideas, date(2026, 12, 17), {"hackernews": 2})

    assert len(messages) == 2
    header = messages[0]["content"]
    assert "2026-12-17" in header
    assert "hackernews: 2件" in header

    idea_message = messages[1]["content"]
    assert idea_message.startswith("# idea name")
    assert "### 課題" in idea_message
    assert "- pain 1" in idea_message
    assert "- pain 2" in idea_message
    assert "### 初期検証方法" in idea_message
    assert "- step 1" in idea_message
    assert "- https://example.com" in idea_message


def test_build_discord_messages_handles_no_source_urls():
    service = NotifyService()
    ideas = [BusinessIdea(pain_point=["pain"], idea="idea", validation_step=["step"], source_urls=[])]

    messages = service.build_discord_messages(ideas, date(2026, 12, 17), {})

    assert "なし" in messages[1]["content"]


def test_build_discord_messages_returns_one_message_per_idea():
    service = NotifyService()
    ideas = [
        BusinessIdea(pain_point=["a"], idea="idea 1", validation_step=["b"], source_urls=[]),
        BusinessIdea(pain_point=["c"], idea="idea 2", validation_step=["d"], source_urls=[]),
    ]

    messages = service.build_discord_messages(ideas, date(2026, 12, 17), {})

    assert len(messages) == 3
    assert messages[1]["content"].startswith("# idea 1")
    assert messages[2]["content"].startswith("# idea 2")
