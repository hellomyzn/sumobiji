import json
import logging
from collections import defaultdict

from google import genai

from model.idea_review import IdeaReview
from model.keyword_stat import KeywordStat
from model.post import CollectedPost
from service.alert_notifier import AlertNotifier
from service.gemini_retry import GEMINI_HTTP_OPTIONS, call_with_retry

logger = logging.getLogger(__name__)

MAX_SAMPLES_PER_KEYWORD = 10

PROMPT_TEMPLATE = """\
以下はキーワード検索でヒットした投稿のサンプルです。キーワードごとに、各投稿が
「そのキーワードが意図する課題・ペイン・欲求を明確に表しているか」を判定してください。

判定は次の3種類です:
- relevant: 投稿内容が課題・ペインを明確に表している
- ambiguous: キーワードには一致するが、文脈だけでは課題かどうか判断しづらい
- noise: 単語の部分一致だけで、意図した文脈と無関係

出力は必ず次のスキーマのJSON配列のみで返してください(説明文やコードブロック記号は不要です):
[
  {{
    "keyword": "(入力と同じキーワードをそのまま転記)",
    "classifications": ["relevant" | "ambiguous" | "noise", ...]
  }}
]
(classificationsはそのキーワードのサンプル1件ごとに1つ、同じ順序で返してください)

キーワードとサンプル投稿:
{samples}
"""


class KeywordAnalysisService:
    def __init__(self, api_key: str, model: str, alert_notifier: AlertNotifier) -> None:
        self._client = genai.Client(api_key=api_key, http_options=GEMINI_HTTP_OPTIONS)
        self._model = model
        self._alert_notifier = alert_notifier

    def analyze(self, posts: list[CollectedPost], reviews: list[IdeaReview]) -> list[KeywordStat]:
        posts_by_keyword = self._group_by_keyword(posts)
        if not posts_by_keyword:
            return []

        noise_rates = self._estimate_noise_rates(posts_by_keyword)
        linked_urls_with_scores = self._collect_linked_scores(reviews)

        stats: list[KeywordStat] = []
        for keyword, keyword_posts in posts_by_keyword.items():
            linked_scores = [
                linked_urls_with_scores[post.url]
                for post in keyword_posts
                if post.url in linked_urls_with_scores
            ]
            idea_link_score = sum(linked_scores) / len(linked_scores) if linked_scores else 0.0
            stats.append(
                KeywordStat(
                    keyword=keyword,
                    hit_count=len(keyword_posts),
                    noise_rate=noise_rates.get(keyword, 0.0),
                    idea_link_score=idea_link_score,
                )
            )
        return stats

    def _group_by_keyword(self, posts: list[CollectedPost]) -> dict[str, list[CollectedPost]]:
        grouped: dict[str, list[CollectedPost]] = defaultdict(list)
        for post in posts:
            for keyword in post.matched_keywords:
                grouped[keyword].append(post)
        return grouped

    def _collect_linked_scores(self, reviews: list[IdeaReview]) -> dict[str, int]:
        scores: dict[str, int] = {}
        for review in reviews:
            for url in review.source_urls:
                scores[url] = review.scores.total
        return scores

    def _estimate_noise_rates(self, posts_by_keyword: dict[str, list[CollectedPost]]) -> dict[str, float]:
        samples_text = "\n\n".join(
            self._format_samples(keyword, keyword_posts[:MAX_SAMPLES_PER_KEYWORD])
            for keyword, keyword_posts in posts_by_keyword.items()
        )
        prompt = PROMPT_TEMPLATE.format(samples=samples_text)

        try:
            response = call_with_retry(
                lambda: self._client.models.generate_content(model=self._model, contents=prompt),
                source="keyword_analysis_service",
                alert_notifier=self._alert_notifier,
            )
        except Exception as error:
            logger.exception("Gemini keyword analysis call failed")
            self._alert_notifier.notify_step_failed(
                source="keyword_analysis_service", error=str(error)
            )
            return {}

        return self._parse_noise_rates(response.text or "")

    def _format_samples(self, keyword: str, posts: list[CollectedPost]) -> str:
        lines = "\n".join(f"  - {post.text}" for post in posts)
        return f"- keyword: {keyword}\n{lines}"

    def _parse_noise_rates(self, text: str) -> dict[str, float]:
        cleaned = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            logger.exception("Failed to parse Gemini keyword analysis response as JSON: %s", text)
            return {}

        noise_rates: dict[str, float] = {}
        for item in data:
            try:
                classifications = item["classifications"]
                if not classifications:
                    continue
                noise_count = sum(1 for c in classifications if c == "noise")
                noise_rates[item["keyword"]] = noise_count / len(classifications)
            except (KeyError, TypeError, ZeroDivisionError):
                logger.exception("Skipping malformed keyword classification item: %s", item)
        return noise_rates
