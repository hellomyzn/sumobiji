import json
import logging
from datetime import date

from google import genai

from model.keyword_tuning_result import (
    KeepKeyword,
    KeywordTuningResult,
    RemoveCandidate,
    WatchKeyword,
)
from service.alert_notifier import AlertNotifier
from service.gemini_retry import GEMINI_HTTP_OPTIONS, call_with_retry

logger = logging.getLogger(__name__)

PROMPT_TEMPLATE = """\
あなたはプロダクトの検索キーワードリストをチューニングする担当者です。以下は、キーワードごとに
日次で記録された累積データ(hit_count: ヒット件数, noise_rate: ノイズ率, idea_link_score: 採用アイデアへの紐付きスコア)です。

このデータをもとに、キーワードリストの見直しが必要かどうかを判断し、改善案を提案してください。

- remove_candidates: ノイズが多い、またはアイデアに紐付いていないキーワード。削除/言い換え/分割の具体案を`suggestion`に書く
- watch: データ不足・ボーダーラインで判断を保留すべきキーワード
- keep: 変更不要な良好なキーワード

現行キーワード一覧に含まれるがヒットが1件もないキーワードも検討対象にしてください(ノイズ率等は参考にできないため、言い換え案やそもそもの有効性を検討する)。

出力は必ず次のスキーマのJSONオブジェクトのみで返してください(説明文やコードブロック記号は不要です):
{{
  "action_required": true または false,
  "summary": "1〜2文の要約",
  "remove_candidates": [
    {{"keyword": "...", "hit_count": 0, "noise_rate": 0.0, "idea_link_score": 0.0, "suggestion": "削除 | 言い換え→... | 分割→...", "reason": "..."}}
  ],
  "watch": [{{"keyword": "...", "reason": "..."}}],
  "keep": [{{"keyword": "...", "noise_rate": 0.0}}]
}}

現行キーワード一覧:
{current_keywords}

累積データ(キーワードごとの日次記録、JSON):
{cumulative_data}
"""

ISSUE_BODY_TEMPLATE = """\
## 概要
{summary}

## REMOVE候補

| キーワード | 累計ヒット数 | 平均ノイズ率 | 平均アイデア紐付きスコア | 提案 | 理由 |
|---|---|---|---|---|---|
{remove_rows}

## 様子見(データ不足・ボーダーライン)
{watch_lines}

## 良好(変更不要)
{keep_lines}

## 参考データ
- 集計元: `footprints/sumobiji/keyword_analysis/keyword_scores.json`
- 対象期間: {start_date} 〜 {end_date}(直近7日)

---
*このIssueは週次GitHub Actionsワークフロー(`.github/workflows/keyword-tuning.yml`)により自動生成されました。対応する場合は`.steering/`でrequirements→design→tasklistの承認を経てから`config/keywords.py`を編集してください。*
"""


class KeywordTuningService:
    def __init__(self, api_key: str, model: str, alert_notifier: AlertNotifier) -> None:
        self._client = genai.Client(api_key=api_key, http_options=GEMINI_HTTP_OPTIONS)
        self._model = model
        self._alert_notifier = alert_notifier

    def propose(
        self, cumulative: dict[str, list[dict]], current_keywords: list[str]
    ) -> KeywordTuningResult:
        prompt = PROMPT_TEMPLATE.format(
            current_keywords="\n".join(f"- {keyword}" for keyword in current_keywords),
            cumulative_data=json.dumps(cumulative, ensure_ascii=False, indent=2),
        )

        try:
            response = call_with_retry(
                lambda: self._client.models.generate_content(model=self._model, contents=prompt),
                source="keyword_tuning_service",
                alert_notifier=self._alert_notifier,
            )
        except Exception as error:
            logger.exception("Gemini keyword tuning call failed")
            self._alert_notifier.notify_step_failed(
                source="keyword_tuning_service", error=str(error)
            )
            return _fallback_result()

        return self._parse_response(response.text or "")

    def _parse_response(self, text: str) -> KeywordTuningResult:
        cleaned = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            logger.exception("Failed to parse Gemini keyword tuning response as JSON: %s", text)
            return _fallback_result()

        try:
            remove_candidates = [
                RemoveCandidate(
                    keyword=item["keyword"],
                    hit_count=int(item["hit_count"]),
                    noise_rate=float(item["noise_rate"]),
                    idea_link_score=float(item["idea_link_score"]),
                    suggestion=item["suggestion"],
                    reason=item["reason"],
                )
                for item in data.get("remove_candidates", [])
            ]
            watch = [
                WatchKeyword(keyword=item["keyword"], reason=item["reason"])
                for item in data.get("watch", [])
            ]
            keep = [
                KeepKeyword(keyword=item["keyword"], noise_rate=float(item["noise_rate"]))
                for item in data.get("keep", [])
            ]
            return KeywordTuningResult(
                action_required=bool(data["action_required"]),
                summary=data["summary"],
                remove_candidates=remove_candidates,
                watch=watch,
                keep=keep,
            )
        except (KeyError, TypeError, ValueError):
            logger.exception("Malformed keyword tuning response: %s", data)
            return _fallback_result()

    def build_issue_title(self, start_date: date, end_date: date) -> str:
        return f"[Keyword Tuning] {start_date.isoformat()}〜{end_date.isoformat()}週: キーワード見直し提案"

    def build_issue_body(
        self, result: KeywordTuningResult, start_date: date, end_date: date
    ) -> str:
        remove_rows = (
            "\n".join(
                f"| {c.keyword} | {c.hit_count} | {c.noise_rate:.0%} | "
                f"{c.idea_link_score:.1f} | {c.suggestion} | {c.reason} |"
                for c in result.remove_candidates
            )
            or "| なし | | | | | |"
        )
        watch_lines = (
            "\n".join(f"- {w.keyword}: {w.reason}" for w in result.watch) or "- なし"
        )
        keep_lines = (
            "\n".join(f"- {k.keyword}({k.noise_rate:.0%})" for k in result.keep) or "- なし"
        )
        return ISSUE_BODY_TEMPLATE.format(
            summary=result.summary,
            remove_rows=remove_rows,
            watch_lines=watch_lines,
            keep_lines=keep_lines,
            start_date=start_date.isoformat(),
            end_date=end_date.isoformat(),
        )


def _fallback_result() -> KeywordTuningResult:
    return KeywordTuningResult(
        action_required=False,
        summary="分析に失敗したため、今回は対応不要として扱います。",
        remove_candidates=[],
        watch=[],
        keep=[],
    )
