from datetime import date

from model.idea import BusinessIdea


class NotifyService:
    def build_discord_payload(
        self,
        ideas: list[BusinessIdea],
        today: date,
        source_counts: dict[str, int],
    ) -> dict:
        footer_text = " / ".join(f"{source}: {count}件" for source, count in source_counts.items())
        fields = [
            {
                "name": idea.idea,
                "value": (
                    f"**課題**: {idea.pain_point}\n"
                    f"**初期検証方法**: {idea.validation_step}\n"
                    f"**元ネタ**: {', '.join(idea.source_urls) or 'なし'}"
                ),
                "inline": False,
            }
            for idea in ideas
        ]
        return {
            "embeds": [
                {
                    "title": f"📈 今日のスモールビジネスアイデア ({today.isoformat()})",
                    "fields": fields,
                    "footer": {"text": footer_text} if footer_text else None,
                }
            ]
        }
