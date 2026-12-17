from datetime import date

from model.idea import BusinessIdea


class NotifyService:
    def build_discord_messages(
        self,
        ideas: list[BusinessIdea],
        today: date,
        source_counts: dict[str, int],
    ) -> list[dict]:
        footer_text = " / ".join(f"{source}: {count}件" for source, count in source_counts.items())
        header = f"# 📈 今日のスモールビジネスアイデア ({today.isoformat()})\n{len(ideas)}件のドラフトアイデア"
        if footer_text:
            header += f"\n-# {footer_text}"

        messages = [{"content": header}]
        messages.extend({"content": self._format_idea(idea)} for idea in ideas)
        return messages

    def _format_idea(self, idea: BusinessIdea) -> str:
        pain_lines = "\n".join(f"- {line}" for line in idea.pain_point)
        step_lines = "\n".join(f"- {line}" for line in idea.validation_step)
        url_lines = "\n".join(f"- {url}" for url in idea.source_urls) or "- なし"
        return (
            f"# {idea.idea}\n\n"
            f"### 課題\n{pain_lines}\n\n"
            f"### 初期検証方法\n{step_lines}\n\n"
            f"### 元ネタ\n{url_lines}"
        )
