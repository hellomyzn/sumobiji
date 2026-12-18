# design.md (Gemini呼び出しのリトライ・タイムアウト + 実行履歴/エラーのDiscord通知)

## 実装アプローチ

- Gemini呼び出しは自前の関数`call_with_retry()`でラップする(SDKの`retry_options`は使わない。各試行ごとの通知フックが必要なため)
- 通知文言は`config/alert_messages.py`にテンプレート文字列(`.format()`用プレースホルダー付き)としてまとめ、`service/alert_notifier.py`の`AlertNotifier`がそれを使ってDiscordへ送信する
- `AlertNotifier`はRunごとに1つ生成し、`daily_controller` / `keyword_tuning_controller` / 各Gemini呼び出しservice / `collector_service`に注入する。内部でリトライ回数をカウントし、最終サマリーに反映する
- 既存の「部分的失敗への耐性」(1ステップ失敗で全体を止めない)という設計は変えない。通知はこの判断ロジックに割り込まず、サイドエフェクトとして追加するだけ

## 新規コンポーネント

| ファイル | 役割 |
|---|---|
| `src/config/alert_messages.py` | 通知文言テンプレート(`RUN_STARTED` / `RETRY_OCCURRED` / `STEP_FAILED` / `RUN_CRASHED` / `RUN_SUMMARY_DAILY` / `RUN_SUMMARY_WEEKLY`) |
| `src/service/alert_notifier.py` | `AlertNotifier`。テンプレートに値を埋め込み`discord_notifier.send()`で送信。`retry_count`を内部カウント |
| `src/service/gemini_retry.py` | `call_with_retry(fn, *, source, alert_notifier)`。`google.genai.errors.APIError`を捕捉し、`code`が`408`/`429`/`5xx`なら最大3回まで指数バックオフでリトライ。`GEMINI_HTTP_OPTIONS`(timeout=120000ms)定数もここに置き、4サービスのClient生成で共通利用 |

## 変更するコンポーネント

| ファイル | 変更内容 |
|---|---|
| `src/service/analyzer_service.py` / `review_service.py` / `keyword_analysis_service.py` / `keyword_tuning_service.py` | `__init__`に`alert_notifier`を追加。`genai.Client(..., http_options=GEMINI_HTTP_OPTIONS)`。`generate_content`呼び出しを`call_with_retry()`でラップ。最終失敗時(リトライ上限到達)は既存のexcept節で`alert_notifier.notify_step_failed(source=..., error=...)`を呼んでから従来通り空リストを返す |
| `src/service/collector_service.py` | `__init__`に`alert_notifier`を追加。`repository.fetch()`の`except Exception`節で`alert_notifier.notify_step_failed(source=repository.__class__.__name__, error=...)`を呼ぶ(リポジトリ単位、Bluesky内の1キーワードごとの検索失敗は対象外) |
| `src/repository/github_issue_repository.py` | 変更なし(`repository`は`service`に依存しない方針のため、`AlertNotifier`は注入しない) |
| `src/controller/keyword_tuning_controller.py` | `github_issue_repository.create_issue()`が`None`を返した場合、controller側で`alert_notifier.notify_step_failed(source="github_issue_repository", ...)`を呼ぶ |
| `src/controller/daily_controller.py` | `run()`の冒頭で`alert_notifier.notify_run_started()`。全体を`try/except`で囲み、未捕捉の例外は`notify_run_crashed()`してから再送出(GitHub Actionsのジョブを失敗扱いにする)。正常終了時に`notify_daily_summary(post_count, idea_count, pursue_count, warning_keyword_count)`を呼ぶ(値は`run()`内で集計) |
| `src/controller/keyword_tuning_controller.py` | 同様に`notify_run_started()` / `try-except`での`notify_run_crashed()` / 正常終了時`notify_weekly_summary(action_required, remove_count, issue_url)` |
| `src/config/settings.py` | `Settings`・`KeywordTuningSettings`両方に`discord_alert_webhook_url` / `github_server_url` / `github_run_id`を追加(`GITHUB_REPOSITORY`は`KeywordTuningSettings`に既存。`Settings`側にも追加)。GitHub系はローカル実行時に存在しないため`os.environ.get(..., "")`で空文字許容 |
| `src/main.py` / `src/main_keyword_tuning.py` | `run_url`を組み立て(`github_server_url` / `github_repository` / `github_run_id`が全て揃っていれば`f"{server}/{repo}/actions/runs/{run_id}"`、どれか欠けていれば`"ローカル実行"`)。`AlertNotifier`を生成し、各serviceへDI配線する |
| `.github/workflows/daily.yml` | `DISCORD_ALERT_WEBHOOK_URL` / `GITHUB_SERVER_URL`(`${{ github.server_url }}`)/ `GITHUB_RUN_ID`(`${{ github.run_id }}`)/ `GITHUB_REPOSITORY`(`${{ github.repository }}`)を`env:`に追加。「Commit footprints updates」ステップに`if: failure()`の後続ステップを追加し、`curl`で同じWebhookにエラー通知する |
| `.github/workflows/keyword-tuning.yml` | 同様に`DISCORD_ALERT_WEBHOOK_URL` / `GITHUB_SERVER_URL` / `GITHUB_RUN_ID`を`env:`に追加(`GITHUB_REPOSITORY`は既存) |
| `README.md` | Secrets一覧に`DISCORD_ALERT_WEBHOOK_URL`を追記 |

## リトライ判定ロジック

```python
retryable = error.code in {408, 429} or error.code >= 500
```

- `400` / `403` / `404`等は`retryable=False`、即座に失敗
- 最大3回(初回+2回)。バックオフ: 1回目失敗後1秒待機、2回目失敗後2秒待機

## 実行サマリーに必要な集計値

- `daily_controller`: `len(posts)` / `len(ideas)` / `reviews`のうち`verdict=="pursue"`の件数 / `stats`のうち`notify_service`の`NOISE_RATE_WARNING_THRESHOLD`相当の「要注意」件数。いずれも`run()`内で既存のローカル変数から算出できる(新規の集計処理は不要)
- `keyword_tuning_controller`: `result.action_required` / `len(result.remove_candidates)` / `issue_url`。いずれも既存の変数からそのまま使える
- `retry_count`: `AlertNotifier`が内部でカウントしたものをそのまま使う

## 影響範囲・既知の制約

- footprintsへのcommit/push失敗はPythonコードの外(ワークフローYAMLのbashステップ)で起きるため、Python側の`AlertNotifier`は使わず、YAML内で直接`curl`する(アラート文言は`alert_messages.py`と重複するが、Python非依存の場所なのでやむを得ない)
- Discord通知自体の送信失敗は対象外(アラート経路が落ちている可能性があり、通知のための通知は堂々巡りになるため。`discord_notifier.py`の既存ログ出力のみ)
- 未捕捉の例外発生時にジョブを失敗扱いにする(再送出する)方針に変更する。これにより、今まで「成功」扱いだった一部の異常系がGitHub Actions上で赤く表示されるようになる点に留意(意図した変更)
