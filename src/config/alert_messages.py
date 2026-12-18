RUN_STARTED = "🚀 実行開始({run_label})\nrun_at: {run_at}"

RETRY_OCCURRED = (
    "⚠️ {source}呼び出しリトライ ({attempt}/{max_attempts}回目)\n"
    "エラー: {error}\n"
    "{wait_seconds}秒後に再試行します。"
)

STEP_FAILED = (
    "⚠️ ステップ失敗(このステップはスキップして続行します)\n"
    "-# {source} / {run_label} (run_at: {run_at})\n\n"
    "### エラー内容\n{error}\n\n"
    "[GitHub Actions Runを見る]({run_url})"
)

RUN_CRASHED = (
    "🚨 実行が異常終了しました\n"
    "-# {run_label} (run_at: {run_at})\n\n"
    "### エラー内容\n{error}\n\n"
    "[GitHub Actions Runを見る]({run_url})"
)

RUN_SUMMARY_DAILY = (
    "✅ 実行完了({run_label})\n"
    "-# run_at: {run_at}\n\n"
    "- 収集投稿数: {post_count}件\n"
    "- ドラフトアイデア数: {idea_count}件\n"
    "- レビューpursue判定: {pursue_count}件\n"
    "- キーワード要注意数: {warning_keyword_count}件\n"
    "- リトライ発生回数: {retry_count}回"
)

RUN_SUMMARY_WEEKLY = (
    "✅ 実行完了({run_label})\n"
    "-# run_at: {run_at}\n\n"
    "- 対応要否: {action_required_label}\n"
    "- REMOVE候補: {remove_count}件\n"
    "- Issue: {issue_url}\n"
    "- リトライ発生回数: {retry_count}回"
)
