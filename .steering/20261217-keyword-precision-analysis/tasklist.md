# tasklist.md (キーワードヒット精度分析)

関連: [Issue #4](https://github.com/hellomyzn/sumobiji/issues/4), [Issue #5](https://github.com/hellomyzn/sumobiji/issues/5)

## 前提(実施済み)

- [x] `CollectedPost.matched_keywords`の記録

## Issue #5: アイデア精査のGemini自動化(前提機能)

- [x] `src/model/idea_review.py`: `IdeaReview`データクラス(idea, pain_point, validation_step, source_urls, scores, total_score, verdict, reasoning, reviewed_by)
- [x] `src/service/review_service.py`: Geminiでドラフトアイデアを採点・判定
- [x] `src/repository/review_archive_repository.py`: `footprints/sumobiji/reviewed/<date>.json`の読み書き(`/review-ideas`と同じスキーマ、`reviewed_by`で区別)
- [x] `src/controller/daily_controller.py`にアイデア精査ステップを追加
- [x] `notify_service` / `discord_notifier`経由で`DISCORD_REVIEW_WEBHOOK_URL`に通知
- [x] `.env.template` / README / `.github/workflows/daily.yml`に`DISCORD_REVIEW_WEBHOOK_URL`をGitHub Secretsとして追加
- [x] `.claude/commands/review-ideas.md`を更新(footprintsのgit pullを追加、自動精査済み日付は自然にスキップ)
- [x] テスト: `review_service`のパース・判定ロジック

## Issue #4: キーワード精度分析・累積スコア

- [x] `src/service/keyword_analysis_service.py`: ノイズ率判定(Gemini)+アイデア紐付きスコア算出(コード)
- [x] `src/repository/keyword_score_repository.py`: 日次スナップショット保存 + `keyword_scores.json`への累積追記
- [x] `src/controller/daily_controller.py`にキーワード評価ステップを追加
- [x] `DISCORD_KEYWORD_WEBHOOK_URL`への通知
- [x] `.env.template` / README / `.github/workflows/daily.yml`に`DISCORD_KEYWORD_WEBHOOK_URL`を追加
- [x] テスト: キーワードごとの集計・ノイズ率・アイデア紐付きスコア算出ロジック

## キーワードチューニング (`make keyword`)

- [x] `src/tools/tune_keywords.py`: `keyword_scores.json`を読み、REMOVE/KEEP/WATCHに分類し`latest_report.md`を出力(機械的集計、LLM不要)
- [x] `Makefile`に`keyword`ターゲットを追加(`git pull` → ステップA: Docker内で集計 → ステップB: ホストで`claude -p`による改善提案)
- [x] `.claude/commands/review-ideas.md`のステップ1に、footprintsの`git pull`を追加
- [x] `claude -p`のプロンプトに、キーワード改善案に加えて評価基準・閾値自体の妥当性検討も含める
- [x] README / `docs/functional-design.md`に`make keyword`の説明を追記

## ドキュメント更新

- [x] `docs/functional-design.md`にIssue #5・#4のコンポーネント(review_service, keyword_analysis_service等)とデータフローを反映
- [x] `docs/repository-structure.md`にfootprints配下の新規ディレクトリ(`keyword_analysis/`)を反映

## 検証

- [x] `make build && make run`でドラフト生成→アイデア精査→キーワード評価まで一連で動くことを確認(実機、Gemini 3回ともHTTP 200)
- [x] 3チャンネル(ドラフト/レビュー/キーワード)それぞれにDiscord通知が届くことを確認(ユーザー確認済み、読みやすいとの回答)
- [x] `keyword_scores.json`が日をまたいで累積されること(上書きされないこと)を確認(2026-12-17分・2026-12-18分が両方残っていることを確認)
- [x] アイデア紐付きスコアがreview結果と正しく連動することを確認(「に困った」「に困ってます」が精査スコア11・16の平均13.5と一致)
- [x] `make test`(38 passed) / `make lint`(ruff+mypyクリーン)がパスすることを確認
- [x] `tune_keywords.py`(ステップA)単体の動作確認(データ不足のため全キーワードWATCH判定、ロジック通りの想定結果)
- [ ] `make keyword`のステップB(ホスト側`claude -p`)の実地テスト — ネストしたClaude Code起動になるため、ユーザー自身の通常のターミナルで`make keyword`を実行して確認する

## 補足(今回の実行で見つかった運用上の知見)

- `gemini-flash-latest`が一時的に503(高負荷)になることがあった。`GEMINI_MODEL`環境変数で別モデル(例: `gemini-3.5-flash-lite`)に切り替え可能な設計のため、必要なら`.env`のデフォルトを見直す余地がある
- 英語キーワード(`looking for a way to`等)もノイズ率90〜100%と、日本語キーワードと同様に精度が低いことが判明。データが貯まり次第`make keyword`で見直し候補になる見込み
