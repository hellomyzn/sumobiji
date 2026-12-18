import json
import logging

from google import genai

from model.idea import BusinessIdea
from model.post import CollectedPost
from service.alert_notifier import AlertNotifier
from service.gemini_retry import GEMINI_HTTP_OPTIONS, call_with_retry

logger = logging.getLogger(__name__)

MAX_IDEAS = 10

PROMPT_TEMPLATE = """\
以下はSNS・フォーラムの投稿です。これらの投稿から読み取れる生活者・事業者の課題やペインを抽出し、
小さく始められるスモールビジネスのアイデアを、質を保てる範囲で最大10個まで、日本語で提案してください。
(無理に10個埋める必要はない。本当に根拠のあるアイデアだけに絞ってよい)

出力は必ず次のスキーマのJSON配列のみで返してください(説明文やコードブロック記号は不要です)。
`pain_point`と`validation_step`はDiscordで箇条書き表示するため、1項目1文の配列にしてください(段落で書かない):
[
  {{
    "pain_point": ["課題の要点を1文で", "課題の要点を1文で(複数可)"],
    "idea": "提案するスモールビジネスアイデア(1行で簡潔に)",
    "validation_step": ["最初に行う検証ステップを1文で", "次のステップ(複数可)"],
    "source_urls": ["元ネタのURL", ...]
  }}
]

投稿一覧:
{posts}
"""


class AnalyzerService:
    def __init__(self, api_key: str, model: str, alert_notifier: AlertNotifier) -> None:
        self._client = genai.Client(api_key=api_key, http_options=GEMINI_HTTP_OPTIONS)
        self._model = model
        self._alert_notifier = alert_notifier

    def analyze(self, posts: list[CollectedPost]) -> list[BusinessIdea]:
        if not posts:
            return []

        posts_text = "\n".join(
            f"- [{post.source}] {post.text} ({post.url})" for post in posts
        )
        prompt = PROMPT_TEMPLATE.format(posts=posts_text)

        try:
            response = call_with_retry(
                lambda: self._client.models.generate_content(model=self._model, contents=prompt),
                source="analyzer_service",
                alert_notifier=self._alert_notifier,
            )
        except Exception as error:
            logger.exception("Gemini API call failed")
            self._alert_notifier.notify_step_failed(source="analyzer_service", error=str(error))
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
                        pain_point=_as_list(item["pain_point"]),
                        idea=item["idea"],
                        validation_step=_as_list(item["validation_step"]),
                        source_urls=item.get("source_urls", []),
                    )
                )
            except (KeyError, TypeError):
                logger.exception("Skipping malformed idea item: %s", item)
        return ideas[:MAX_IDEAS]


def _as_list(value: object) -> list[str]:
    """Geminiが配列ではなく単一の文字列を返した場合でも1件のリストとして扱う。"""
    if isinstance(value, list):
        return [str(v) for v in value]
    return [str(value)]
