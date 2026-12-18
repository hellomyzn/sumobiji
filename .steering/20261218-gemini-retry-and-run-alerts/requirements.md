# requirements.md (Gemini呼び出しのリトライ・タイムアウト + 実行履歴/エラーのDiscord通知)

## 背景

Issue #9。`main_keyword_tuning.py`のworkflow_dispatchテスト実行中、`analyzer_service`のGemini呼び出しが`503 Service Unavailable`で失敗し、例外を握りつぶして空リストを返す既存の設計(`except Exception: ...; return []`)により「アイデア0件」として静かにスキップされた。`503`はGemini側の一時的な過負荷によるもので、リトライすれば成功する可能性が高いにもかかわらず、現状はリトライせず即座に諦めている。さらに、何が起きたか(リトライしたか・失敗したか・そもそも何件処理したか)が一切記録・通知されず、実行結果の可視性が低い。

## 変更・追加する機能

### A. Gemini呼び出しのリトライ・タイムアウト

1. Gemini呼び出し用の共通リトライラッパー(新規モジュール)を実装し、`analyzer_service` / `review_service` / `keyword_analysis_service` / `keyword_tuning_service`の4箇所すべてで使う
2. タイムアウト: 1リクエストあたり120秒(`google-genai`の`types.HttpOptions(timeout=120_000)`をClient生成時に設定)
3. 最大試行回数: 3回(初回+リトライ2回)
4. リトライ対象の判定: `google.genai.errors.APIError`を捕捉し、`error.code`が`408`・`429`・`500`番台のときのみリトライする。それ以外(`400`/`403`/`404`等、恒久的エラー)は即座に失敗として扱う
5. バックオフ: 指数バックオフ(初回待ち30秒、2回目60秒。実地検証でGemini高負荷時は短い待機では回復しないことが分かったため、当初案の1秒/2秒から延長)
6. リトライが発生するたびに(Bの)アラート通知を呼び出す。SDK組み込みの`retry_options`は使わず、自前のループで実装する(各試行ごとのリアルタイム通知が要件のため)

### B. 実行履歴・エラーのDiscord通知

1. 新規Secret`DISCORD_ALERT_WEBHOOK_URL`を追加し、専用チャンネルに通知する(新規専用webhook)
2. 通知を担当する新規コンポーネント(`AlertNotifier`)を実装し、`daily_controller` / `keyword_tuning_controller`と4つのGemini呼び出しserviceに注入する
3. 通知タイミングと内容:
   - **実行開始時**: 「🚀 実行開始」(日次 or 週次、`run_at`)
   - **Gemini呼び出しのリトライ発生時**: 各試行ごとにリアルタイムで「⚠️ リトライ(N/3回目) [呼び出し元]: <エラーのcode・message>」
   - **リトライ上限到達時、または想定外の例外発生時**: 「🚨 エラー: <エラー内容>」+ GitHub ActionsのRun URL。URLは`GITHUB_SERVER_URL`/`GITHUB_REPOSITORY`/`GITHUB_RUN_ID`から組み立てる(いずれか欠けている=ローカル実行時は「ローカル実行」と表示する)
   - **正常終了時**: 実行サマリーを通知する。項目: 収集投稿数、ドラフトアイデア数、レビューで`pursue`判定になった件数、キーワード評価で「要注意」判定になった件数、このRun中に発生したリトライ回数の合計
4. `AlertNotifier`はRunごとに1つインスタンス化し、リトライ回数を内部でカウントして最終サマリーに反映する
5. 既存の「部分的失敗への耐性」(1ソース・1ステップの失敗で全体を止めない)という設計方針は変更しない。通知はあくまで可視化のためのサイドエフェクトであり、パイプラインの継続・スキップ判断ロジック自体は変えない

## 受け入れ条件

- Gemini呼び出しが`408`/`429`/`5xx`で失敗した場合、最大3回まで指数バックオフでリトライされる
- `400`/`403`/`404`等の恒久的エラーではリトライされず即座に失敗する
- リトライが発生するたびに`DISCORD_ALERT_WEBHOOK_URL`にリアルタイムで通知される
- 日次・週次それぞれの実行開始時・正常終了時(サマリー付き)・エラー時(GitHub Actions Run URL付き)に通知される
- ローカル実行時(`GITHUB_RUN_ID`等が無い場合)でもエラーなく動作し、Run URLの代わりに「ローカル実行」と表示される
- 既存の日次・週次パイプラインの成功/失敗判定・継続条件(新規投稿0件ならスキップ等)は変更されない
- 4つのGemini呼び出しservice全てで、リトライ設定・ロジックが共通モジュール経由で重複なく適用されている

## 制約事項

- リトライ・タイムアウトの秒数やバックオフのパラメータは1箇所の定数にまとめ、個別serviceに直書きしない
- `DISCORD_ALERT_WEBHOOK_URL`はREADME・`.github/workflows/*.yml`のSecrets一覧に追記する(値そのものはコードにハードコードしない)
- `AlertNotifier`への依存注入は既存の`notify_service` / `discord_notifier`の構成パターン(DI配線は`main.py` / `main_keyword_tuning.py`)を踏襲する
- GitHub Actions標準の`GITHUB_SERVER_URL` / `GITHUB_REPOSITORY` / `GITHUB_RUN_ID`はワークフローYAMLの`env:`で明示的に渡す(他の環境変数と同様の方式に揃える)
