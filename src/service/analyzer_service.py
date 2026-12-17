import json
import logging

from google import genai

from model.idea import BusinessIdea
from model.post import CollectedPost

logger = logging.getLogger(__name__)

PROMPT_TEMPLATE = """\
以下はSNS・フォーラムの投稿です。これらの投稿から読み取れる生活者・事業者の課題やペインを抽出し、
小さく始められるスモールビジネスのアイデアを2〜3個、日本語で提案してください。

出力は必ず次のスキーマのJSON配列のみで返してください(説明文やコードブロック記号は不要です):
[
  {{
    "pain_point": "投稿から読み取れる課題",
    "idea": "提案するスモールビジネスアイデア",
    "validation_step": "最初に行うべき検証方法",
    "source_urls": ["元ネタのURL", ...]
  }}
]

投稿一覧:
{posts}
"""


class AnalyzerService:
    def __init__(self, api_key: str, model: str) -> None:
        self._client = genai.Client(api_key=api_key)
        self._model = model

    def analyze(self, posts: list[CollectedPost]) -> list[BusinessIdea]:
        if not posts:
            return []

        posts_text = "\n".join(
            f"- [{post.source}] {post.text} ({post.url})" for post in posts
        )
        prompt = PROMPT_TEMPLATE.format(posts=posts_text)

        try:
            response = self._client.models.generate_content(
                model=self._model, contents=prompt
            )
        except Exception:
            logger.exception("Gemini API call failed")
            return []

        return self._parse_response(response.text or "")

    def _parse_response(self, text: str) -> list[BusinessIdea]:
        cleaned = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            logger.exception("Failed to parse Gemini response as JSON: %s", text)
            return []

        ideas: list[BusinessIdea] = []
        for item in data:
            try:
                ideas.append(
                    BusinessIdea(
                        pain_point=item["pain_point"],
                        idea=item["idea"],
                        validation_step=item["validation_step"],
                        source_urls=item.get("source_urls", []),
                    )
                )
            except (KeyError, TypeError):
                logger.exception("Skipping malformed idea item: %s", item)
        return ideas
