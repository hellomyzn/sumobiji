# tasklist.md (Gemini呼び出しのリトライ・タイムアウト + 実行履歴/エラーのDiscord通知)

## 実装タスク

- [x] 1. `src/config/alert_messages.py`を新規作成(`RUN_STARTED` / `RETRY_OCCURRED` / `STEP_FAILED` / `RUN_CRASHED` / `RUN_SUMMARY_DAILY` / `RUN_SUMMARY_WEEKLY`の各テンプレート)
- [x] 2. `src/service/alert_notifier.py`を新規作成(`AlertNotifier`。`notify_run_started` / `notify_retry` / `notify_step_failed` / `notify_run_crashed` / `notify_daily_summary` / `notify_weekly_summary`。`retry_count`を内部カウント)
- [x] 3. `src/service/gemini_retry.py`を新規作成(`call_with_retry(fn, *, source, alert_notifier)`、リトライ判定ロジック、`GEMINI_HTTP_OPTIONS`定数)
- [x] 4. `src/service/analyzer_service.py` / `review_service.py` / `keyword_analysis_service.py` / `keyword_tuning_service.py`を変更: `alert_notifier`をコンストラクタ注入、`Client`生成に`GEMINI_HTTP_OPTIONS`適用、`generate_content`呼び出しを`call_with_retry()`でラップ、最終失敗時に`notify_step_failed`を呼ぶ
- [x] 5. `src/service/collector_service.py`を変更: `alert_notifier`を注入し、リポジトリ単位の`fetch()`失敗時に`notify_step_failed`を呼ぶ
- [x] 6. `src/repository/github_issue_repository.py`は変更しない(`repository`は`service`に依存しない方針のため)。代わりに`keyword_tuning_controller.py`が`create_issue()`の戻り値`None`を見て`notify_step_failed`を呼ぶ
- [x] 7. `src/controller/daily_controller.py`を変更: `run()`冒頭で`notify_run_started`、全体を`try/except`で囲み未捕捉例外は`notify_run_crashed`後に再送出、正常終了時に`notify_daily_summary`(収集投稿数・ドラフト数・pursue件数・要注意キーワード数)
- [x] 8. `src/controller/keyword_tuning_controller.py`を変更: 同様に`notify_run_started` / `try-except`+`notify_run_crashed` / `notify_weekly_summary`(対応要否・REMOVE候補数・Issue URL)
- [x] 9. `src/config/settings.py`を変更: `Settings` / `KeywordTuningSettings`に`discord_alert_webhook_url` / `github_server_url` / `github_run_id`(`Settings`には`github_repository`も)を追加。GitHub系は`os.environ.get(..., "")`で空文字許容
- [x] 10. `src/main.py` / `src/main_keyword_tuning.py`を変更: `run_url`組み立て、`AlertNotifier`生成、各serviceへのDI配線を更新
- [x] 11. `.github/workflows/daily.yml`を変更: `DISCORD_ALERT_WEBHOOK_URL` / `GITHUB_SERVER_URL` / `GITHUB_RUN_ID` / `GITHUB_REPOSITORY`を`env:`に追加。「Commit footprints updates」ステップの後に`if: failure()`の通知ステップ(`curl`)を追加
- [x] 12. `.github/workflows/keyword-tuning.yml`を変更: `DISCORD_ALERT_WEBHOOK_URL` / `GITHUB_SERVER_URL` / `GITHUB_RUN_ID`を`env:`に追加
- [x] 13. `README.md`のSecrets一覧に`DISCORD_ALERT_WEBHOOK_URL`を追記
- [x] 14. 既存テストの更新: `test_analyzer_service.py` / `test_review_service.py` / `test_keyword_analysis_service.py` / `test_keyword_tuning_service.py` / `test_collector_service.py`のコンストラクタ呼び出しに`alert_notifier`(スタブ/モック)を追加
- [x] 15. 新規テスト追加: `test_gemini_retry.py`(リトライ回数・バックオフ・リトライ対象外コードでの即時失敗)、`test_alert_notifier.py`(各メッセージの組み立て・`retry_count`カウント)
- [x] 16. `make lint` / 型チェック(`ruff` / `mypy`)、`make test`を実施(61件パス)
- [x] 17. `DISCORD_ALERT_WEBHOOK_URL`をGitHub Secretsに登録してもらう(ユーザー側作業)
- [x] 18. `workflow_dispatch`で日次・週次を実行し、実行開始・正常終了サマリーの通知を確認する。可能であれば意図的にリトライ・失敗ケースも確認する(Gemini実障害に遭遇し、リトライ・ステップ失敗・リトライ成功・正常サマリーのすべてのパターンを実地確認できた)

## 完了条件

- Gemini呼び出しが`408`/`429`/`5xx`で3回まで指数バックオフでリトライされ、各試行がDiscordに通知される
- `400`/`403`/`404`等はリトライされず即座に失敗する
- 日次・週次とも、実行開始・正常終了時サマリー・ステップ失敗・実行クラッシュがそれぞれ`DISCORD_ALERT_WEBHOOK_URL`に通知される
- ローカル実行時(`GITHUB_RUN_ID`等が無い)でもエラーなく動作し、Run URLの代わりに「ローカル実行」と表示される
- `ruff` / `mypy` / `pytest`がすべて通る
