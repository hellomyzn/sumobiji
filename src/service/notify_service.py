from datetime import date

from model.idea import BusinessIdea
from model.idea_review import IdeaReview
from model.keyword_stat import KeywordStat

NOISE_RATE_WARNING_THRESHOLD = 0.5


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

    def build_review_messages(self, reviews: list[IdeaReview], today: date) -> list[dict]:
        header = f"# 🔍 アイデア精査結果 ({today.isoformat()})\n-# {len(reviews)}件を精査(Gemini自動)"
        ranked = sorted(reviews, key=lambda r: r.scores.total, reverse=True)

        messages = [{"content": header}]
        messages.extend({"content": self._format_review(review)} for review in ranked)
        return messages

    def build_keyword_messages(self, stats: list[KeywordStat], today: date) -> list[dict]:
        if not stats:
            return []

        warning = [
            s for s in stats if s.noise_rate >= NOISE_RATE_WARNING_THRESHOLD or s.idea_link_score == 0
        ]
        healthy = [s for s in stats if s not in warning]

        lines = [f"# 🔑 キーワード評価 ({today.isoformat()})", f"-# {len(stats)}個のキーワードを評価", ""]
        lines.append("### 要注意(ノイズ率高 or アイデアに未紐付き)")
        if warning:
            lines.extend(self._format_keyword_line(s) for s in warning)
        else:
            lines.append("- なし")
        lines.append("")
        lines.append("### 良好")
        if healthy:
            lines.extend(self._format_keyword_line(s) for s in healthy)
        else:
            lines.append("- なし")

        return [{"content": "\n".join(lines)}]

    def _format_keyword_line(self, stat: KeywordStat) -> str:
        return (
            f'- "{stat.keyword}": ヒット{stat.hit_count}件 / '
            f"ノイズ率{stat.noise_rate:.0%} / 紐付きスコア{stat.idea_link_score:.1f}"
        )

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

    def _format_review(self, review: IdeaReview) -> str:
        url_lines = "\n".join(f"- {url}" for url in review.source_urls) or "- なし"
        reviewer_label = "Gemini自動" if review.reviewed_by == "gemini" else "Claude手動"
        return (
            f"# [{review.scores.total}/20] {review.idea}\n"
            f"> **判定: {review.verdict}** (評価者: {reviewer_label})\n\n"
            f"### 採点\n"
            f"- トレンド適合性: {review.scores.trend_fit}/5\n"
            f"- 実現可能性: {review.scores.feasibility}/5\n"
            f"- 需要の根拠: {review.scores.demand_evidence}/5\n"
            f"- 差別化: {review.scores.differentiation}/5\n\n"
            f"### 批評\n- {review.reasoning}\n\n"
            f"### 元ネタ\n{url_lines}"
        )
