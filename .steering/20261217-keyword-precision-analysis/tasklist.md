# tasklist.md (キーワードヒット精度分析)

関連: [Issue #4](https://github.com/hellomyzn/sumobiji/issues/4), [Issue #5](https://github.com/hellomyzn/sumobiji/issues/5)

## 前提(実施済み)

- [x] `CollectedPost.matched_keywords`の記録

## Issue #5: アイデア精査のGemini自動化(前提機能)

- [ ] `src/model/idea_review.py`: `IdeaReview`データクラス(idea, pain_point, validation_step, source_urls, scores, total_score, verdict, reasoning, reviewed_by)
- [ ] `src/service/review_service.py`: Geminiでドラフトアイデアを採点・判定
- [ ] `src/repository/review_archive_repository.py`: `footprints/sumobiji/reviewed/<date>.json`の読み書き(`/review-ideas`と同じスキーマ、`reviewed_by`で区別)
- [ ] `src/controller/daily_controller.py`にアイデア精査ステップを追加
- [ ] `notify_service` / `discord_notifier`経由で`DISCORD_REVIEW_WEBHOOK_URL`に通知
- [ ] `.env.template` / README / `.github/workflows/daily.yml`に`DISCORD_REVIEW_WEBHOOK_URL`をGitHub Secretsとして追加
- [ ] `.claude/commands/review-ideas.md`を更新(GitHub Actionsが既に精査済みの日付は自然にスキップされることを明記)
- [ ] テスト: `review_service`のパース・判定ロジック

## Issue #4: キーワード精度分析・累積スコア

- [ ] `src/service/keyword_analysis_service.py`: ノイズ率判定(Gemini)+アイデア紐付きスコア算出(コード)
- [ ] `src/repository/keyword_score_repository.py`: 日次スナップショット保存 + `keyword_scores.json`への累積追記
- [ ] `src/controller/daily_controller.py`にキーワード評価ステップを追加
- [ ] `DISCORD_KEYWORD_WEBHOOK_URL`への通知(`notify_service`相当のフォーマットを流用)
- [ ] `.env.template` / README / `.github/workflows/daily.yml`に`DISCORD_KEYWORD_WEBHOOK_URL`を追加
- [ ] テスト: キーワードごとの集計・ノイズ率・アイデア紐付きスコア算出ロジック

## キーワードチューニング (`make keyword`)

- [ ] `src/tools/tune_keywords.py`: `keyword_scores.json`を読み、REMOVE/KEEP/WATCHに分類し`latest_report.md`を出力(機械的集計、LLM不要)
- [ ] `Makefile`に`keyword`ターゲットを追加(**最初に`git -C <footprintsリポジトリroot> pull`** → ステップA: Docker内で集計 → ステップB: ホストで`claude -p`による改善提案)
- [ ] `.claude/commands/review-ideas.md`のステップ1に、footprintsの`git pull`を追加(同じくリモートの自動更新を取りこぼさないため)
- [ ] `claude -p`のプロンプトに、キーワード改善案に加えて評価基準・閾値自体の妥当性検討も含める
- [ ] README / `docs/functional-design.md`に`make keyword`の説明を追記

## ドキュメント更新

- [ ] `docs/functional-design.md`にIssue #5・#4のコンポーネント(review_service, keyword_analysis_service等)とデータフローを反映
- [ ] `docs/repository-structure.md`にfootprints配下の新規ディレクトリ(`keyword_analysis/`)を反映

## 検証

- [ ] `make build && make run`でドラフト生成→アイデア精査→キーワード評価まで一連で動くことを確認
- [ ] 3チャンネル(ドラフト/レビュー/キーワード)それぞれにDiscord通知が届くことを確認
- [ ] `keyword_scores.json`が日をまたいで累積されること(上書きされないこと)を確認
- [ ] `make keyword`でレポート生成→`claude -p`提案出力までが1コマンドで通ることを確認
- [ ] `make test` / `make lint`がパスすることを確認
