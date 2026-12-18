SOURCE_LABELS = {
    "analyzer_service": "ドラフトアイデア生成",
    "review_service": "アイデア精査",
    "keyword_analysis_service": "キーワード評価",
    "keyword_tuning_service": "キーワードチューニング提案",
    "github_issue_repository": "GitHub Issue作成",
    "HackernewsRepository": "Hacker News取得",
    "BlueskyRepository": "Bluesky取得",
}


def process_label(source: str) -> str:
    return SOURCE_LABELS.get(source, source)


RUN_STARTED = "# 🚀 実行開始({run_label})\nrun_at: {run_at}"

RETRY_OCCURRED = (
    "# ⚠️ {process_label}でリトライ ({attempt}/{max_attempts}回目)\n"
    "-# {source}\n"
    "❌ エラー: {error}\n"
    "{wait_seconds}秒後に再試行します。"
)

RETRY_SUCCEEDED = (
    "# ✅ {process_label}はリトライ後に成功しました ({attempt}回目で成功)\n" "-# {source}"
)

STEP_FAILED = (
    "# ⚠️ {process_label}が失敗しました(このステップはスキップして続行します)\n"
    "-# {source} / {run_label} (run_at: {run_at})\n\n"
    "❌ エラー内容\n{error}\n\n"
    "[GitHub Actions Runを見る]({run_url})"
)

RUN_CRASHED = (
    "# 🚨 実行が異常終了しました\n"
    "-# {run_label} (run_at: {run_at})\n\n"
    "❌ エラー内容\n{error}\n\n"
    "[GitHub Actions Runを見る]({run_url})"
)

RUN_SUMMARY_DAILY = (
    "# ✅ 実行完了({run_label})\n"
    "-# run_at: {run_at}\n\n"
    "- 収集投稿数: {post_count}件\n"
    "- ドラフトアイデア数: {idea_count}件\n"
    "- レビューpursue判定: {pursue_count}件\n"
    "- キーワード要注意数: {warning_keyword_count}件\n"
    "- リトライ発生回数: {retry_count}回"
)

RUN_SUMMARY_WEEKLY = (
    "# ✅ 実行完了({run_label})\n"
    "-# run_at: {run_at}\n\n"
    "- 対応要否: {action_required_label}\n"
    "- REMOVE候補: {remove_count}件\n"
    "- Issue: {issue_url}\n"
    "- リトライ発生回数: {retry_count}回"
)
