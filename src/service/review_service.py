import json
import logging

from google import genai

from model.idea import BusinessIdea
from model.idea_review import IdeaReview, ReviewScores
from model.post import CollectedPost
from service.alert_notifier import AlertNotifier
from service.gemini_retry import GEMINI_HTTP_OPTIONS, call_with_retry

logger = logging.getLogger(__name__)

PROMPT_TEMPLATE = """\
あなたはスモールビジネスのアイデアを精査するレビュアーです。以下のドラフトアイデア一覧を、
それぞれ次の4つの観点で1〜5点で採点し、総合判定(pursue/maybe/drop)と2〜3文の批評を付けてください。

- trend_fit: 市場トレンド適合性
- feasibility: 実現可能性
- demand_evidence: 需要の根拠(元ネタの投稿内容から見て、本当にペインが強そうか)
- differentiation: 差別化(既存サービスとの違いがあるか)

判定の目安: 4項目合計が15点以上は pursue、9〜14点は maybe、8点以下は drop。

出力は必ず次のスキーマのJSON配列のみで返してください(説明文やコードブロック記号は不要です):
[
  {{
    "idea": "(入力と同じアイデア名をそのまま転記)",
    "scores": {{"trend_fit": 1-5, "feasibility": 1-5, "demand_evidence": 1-5, "differentiation": 1-5}},
    "verdict": "pursue" | "maybe" | "drop",
    "reasoning": "批評(2〜3文)"
  }}
]

ドラフトアイデア一覧(元ネタの投稿本文も添付):
{ideas}
"""


class ReviewService:
    def __init__(self, api_key: str, model: str, alert_notifier: AlertNotifier) -> None:
        self._client = genai.Client(api_key=api_key, http_options=GEMINI_HTTP_OPTIONS)
        self._model = model
        self._alert_notifier = alert_notifier

    def review(self, ideas: list[BusinessIdea], posts: list[CollectedPost]) -> list[IdeaReview]:
        if not ideas:
            return []

        post_text_by_url = {post.url: post.text for post in posts}
        ideas_text = "\n\n".join(self._format_idea(idea, post_text_by_url) for idea in ideas)
        prompt = PROMPT_TEMPLATE.format(ideas=ideas_text)

        try:
            response = call_with_retry(
                lambda: self._client.models.generate_content(model=self._model, contents=prompt),
                source="review_service",
                alert_notifier=self._alert_notifier,
            )
        except Exception as error:
            logger.exception("Gemini review call failed")
            self._alert_notifier.notify_step_failed(source="review_service", error=str(error))
            return []

        return self._parse_response(response.text or "", ideas)

    def _format_idea(self, idea: BusinessIdea, post_text_by_url: dict[str, str]) -> str:
        source_lines = "\n".join(
            f"  - {url}: {post_text_by_url.get(url, '(本文取得できず)')}" for url in idea.source_urls
        )
        return (
            f"- idea: {idea.idea}\n"
            f"  pain_point: {'; '.join(idea.pain_point)}\n"
            f"  validation_step: {'; '.join(idea.validation_step)}\n"
            f"  source_posts:\n{source_lines}"
        )

    def _parse_response(self, text: str, ideas: list[BusinessIdea]) -> list[IdeaReview]:
        cleaned = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            logger.exception("Failed to parse Gemini review response as JSON: %s", text)
            return []

        ideas_by_name = {idea.idea: idea for idea in ideas}
        reviews: list[IdeaReview] = []
        for item in data:
            try:
                original = ideas_by_name.get(item["idea"])
                if original is None:
                    logger.warning("Review references unknown idea, skipping: %s", item["idea"])
                    continue
                scores = ReviewScores(
                    trend_fit=int(item["scores"]["trend_fit"]),
                    feasibility=int(item["scores"]["feasibility"]),
                    demand_evidence=int(item["scores"]["demand_evidence"]),
                    differentiation=int(item["scores"]["differentiation"]),
                )
                reviews.append(
                    IdeaReview(
                        idea=original.idea,
                        pain_point=original.pain_point,
                        validation_step=original.validation_step,
                        source_urls=original.source_urls,
                        scores=scores,
                        verdict=item["verdict"],
                        reasoning=item["reasoning"],
                        reviewed_by="gemini",
                    )
                )
            except (KeyError, TypeError, ValueError):
                logger.exception("Skipping malformed review item: %s", item)
        return reviews
