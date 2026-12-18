# decisions.md (Gemini呼び出しのリトライ・タイムアウト + 実行履歴/エラーのDiscord通知)

## 2026-12-18: 本番検証後の調整

GitHub Actions上での`workflow_dispatch`実地検証中、たまたまGemini APIが一時的な障害(503/504)を起こしており、リトライ・ステップ失敗・サマリー通知を実地で確認できた。その結果、以下の問題・改善点が見つかったため追加修正した。

### 1. タイムゾーンのズレ(バグ)

GitHub Actionsのランナーは既定でUTCのため、`datetime.now()`で生成した`run_at`がUTC時刻のままDiscordに表示され、JSTのつもりの時刻表示とズレていた(ローカルはDockerの`TZ=Asia/Tokyo`で正しく見えていたため気づきにくかった)。

**対応**: `config/settings.py`に`JST = ZoneInfo("Asia/Tokyo")`を定義し、`daily_controller.py` / `keyword_tuning_controller.py` / `main.py` / `main_keyword_tuning.py` / `idea_archive_repository.py` / `review_archive_repository.py`の`datetime.now()` / `date.today()`をすべて`datetime.now(JST)`ベースに統一した。

### 2. リトライ間隔が短すぎた

当初の1秒→2秒という間隔では、Geminiの"high demand"による一時的な過負荷の解消を待つには短すぎる可能性がある。

**対応**: `INITIAL_BACKOFF_SECONDS`を1.0から30.0に変更(30秒→60秒待機)。

### 3. 通知メッセージの見た目・分かりやすさ

- 見出しがプレーンテキストで目立たなかった → 全テンプレートに`###`のMarkdown見出しを付けた
- エラー内容に専用の絵文字が無く「エラー感」が薄かった → `❌`を追加
- 「ステップ失敗」とだけ表示され、どの工程か分かりにくかった(`review_service`等の内部名がいきなり出てくる) → `config/alert_messages.py`に`SOURCE_LABELS`(例: `review_service` → `アイデア精査`)を追加し、日本語の工程名を見出しに出す。内部名は`-#`の補足行に残す

### 4. キーワード評価のDiscord表示

`/`区切りの1行表示はスマホで読みにくいとの指摘があり、`"キーワード"` → `- ヒット: N件` / `- ノイズ率: N%` / `- 紐付きスコア: N`の入れ子箇条書きに変更した(`notify_service.py`の`_format_keyword_line`)。
