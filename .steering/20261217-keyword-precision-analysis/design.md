# design.md (キーワードヒット精度分析)

## 全体パイプライン(毎日自動・GitHub Actions)

```
収集(collector_service, matched_keywords付き)
  → ドラフトアイデア生成(analyzer_service, 既存)
      → footprints/ideas/<date>.json|.md, DISCORD_WEBHOOK_URL
  → アイデア精査(review_service, 新規 / Issue #5)
      → footprints/reviewed/<date>.json, DISCORD_REVIEW_WEBHOOK_URL
  → キーワード評価(keyword_analysis_service, 新規 / 本Issue)
      → footprints/keyword_analysis/<date>.json|.md
      → footprints/keyword_analysis/keyword_scores.json (累積)
      → DISCORD_KEYWORD_WEBHOOK_URL
```

いずれもGemini APIを使用(1日合計3回、requirements.md参照)。`/review-ideas`(ローカルClaude Code)は手動フォールバックとして残す。

## 保存場所の方針

- **`config/keywords.py`(git管理)**: キーワードリストそのもの。アプリの振る舞いを決めるコードであり、footprintsの「ソースコードを含まない」原則にも反するため、今まで通りgitで管理する
- **`footprints/sumobiji/`配下(footprints管理)**: `reviewed/<date>.json`(精査結果)、`keyword_analysis/<date>.json|.md`(日次スナップショット)、`keyword_analysis/keyword_scores.json`(累積)

## 新規コンポーネント

### `service/review_service.py` (Issue #5)

- `review(ideas: list[BusinessIdea], posts: list[CollectedPost]) -> list[IdeaReview]`
- Geminiに、ドラフトアイデア一覧を渡し、`/review-ideas`と同じ観点(トレンド適合性・実現可能性・需要の根拠・差別化、各1〜5点)で採点・判定(`pursue`/`maybe`/`drop`)させる
- 出力は`model/idea_review.py`の`IdeaReview`(idea, pain_point, validation_step, source_urls, scores, total_score, verdict, reasoning, reviewed_by="gemini")

### `repository/review_archive_repository.py` (Issue #5)

- `save(reviews: list[IdeaReview], today: date) -> None`: `footprints/sumobiji/reviewed/<date>.json`に保存(`/review-ideas`が書き込むものと同じファイル・スキーマ。`reviewed_by`フィールドで"gemini"か"claude"かを区別する)
- `exists(date) -> bool`: 既に精査済みかどうかの判定(`/review-ideas`側の「未精査日付」検出にも使う)

### `service/keyword_analysis_service.py` (本Issue)

- `analyze(posts: list[CollectedPost], reviews: list[IdeaReview]) -> list[KeywordStat]`
- `posts`を`matched_keywords`でグルーピングし、キーワードごとに:
  1. **ヒット件数**: そのキーワードの投稿数
  2. **ノイズ率**: ヒット投稿から最大10件サンプリングし、Geminiに`relevant`/`ambiguous`/`noise`を判定させる(1回のプロンプトで全キーワード分まとめて評価する)
  3. **アイデア紐付きスコア**: `reviews`の`source_urls`に、そのキーワードの投稿URLが含まれるかを**コード側で機械的に**判定し、該当する`IdeaReview.total_score`の平均値を算出(紐付くideaがなければ0)

### `repository/keyword_score_repository.py` (本Issue)

- `append_daily_result(date, keyword_stats: list[KeywordStat]) -> None`:
  - `footprints/sumobiji/keyword_analysis/<date>.json` / `.md` に当日分のスナップショットを保存
  - `footprints/sumobiji/keyword_analysis/keyword_scores.json` の累積データを更新(キーワードごとに日別の`{date, hit_count, noise_rate, idea_link_score}`を配列で追記していく。過去分は上書きしない)

累積ファイルのスキーマ例:
```json
{
  "に困ってる": [
    {"date": "2026-12-17", "hit_count": 12, "noise_rate": 0.6, "idea_link_score": 3.0},
    {"date": "2026-12-18", "hit_count": 8, "noise_rate": 0.5, "idea_link_score": 0.0}
  ],
  "someone should build": [
    {"date": "2026-12-17", "hit_count": 3, "noise_rate": 0.0, "idea_link_score": 16.0}
  ]
}
```
この形式なら、将来キーワードごとに時系列の折れ線グラフ(ノイズ率の推移、アイデア紐付きスコアの推移など)を作りやすい。

## 良い/悪いキーワードの仮定義(再掲)

- **良いキーワード**: ヒット数が少なくても`idea_link_score`が高い
- **悪いキーワード**: `hit_count`は多いが`noise_rate`が高い、または`idea_link_score`が低い(0が続く)

閾値は実データを見ながら後日調整する(今回は仮定義のまま算出・表示するところまで)。

## DailyControllerへの組み込み

```python
def run(self) -> None:
    posts = self._collector_service.collect_new_posts()
    if not posts:
        return
    ideas = self._analyzer_service.analyze(posts)
    if not ideas:
        return
    self._idea_archive_repository.save(ideas, today)
    self._notify_draft(ideas, posts)              # 既存

    reviews = self._review_service.review(ideas, posts)       # Issue #5
    if reviews:
        self._review_archive_repository.save(reviews, today)
        self._notify_review(reviews)                           # DISCORD_REVIEW_WEBHOOK_URL

    keyword_stats = self._keyword_analysis_service.analyze(posts, reviews)  # 本Issue
    self._keyword_score_repository.append_daily_result(today, keyword_stats)
    self._notify_keyword_analysis(keyword_stats)               # DISCORD_KEYWORD_WEBHOOK_URL

    self._mark_seen(posts)  # 既存
```

アイデア精査・キーワード評価のいずれかが失敗しても、他のステップ(通知・既読化)は止めない(既存の部分的失敗への耐性方針を踏襲)。

## 新規環境変数

| 変数 | 用途 | GitHub Secrets登録 |
|---|---|---|
| `DISCORD_REVIEW_WEBHOOK_URL` | アイデア精査結果の投稿先(Issue #5)。これまでローカル専用だったが自動化に伴い必要 | 必要 |
| `DISCORD_KEYWORD_WEBHOOK_URL` | キーワード評価結果の投稿先(新規チャンネル) | 必要 |

## キーワードのチューニング方法 (`make keyword`)

毎日の自動分析は「提案材料を貯める」ところまでで、`config/keywords.py`の実際の変更は行わない。`make keyword`を**集計(機械的)→提案(Claude Code)**の二段構成にする。

### ステップA: 集計(Docker内のPythonスクリプト、LLM不要)

`src/tools/tune_keywords.py`が以下を行う:

1. `footprints/sumobiji/keyword_analysis/keyword_scores.json`(累積データ)を読み込む
2. キーワードごとに、直近の傾向(例: 直近7日間、またはデータが貯まっている全期間)で以下を集計する:
   - 平均ノイズ率、平均アイデア紐付きスコア、累計ヒット件数、データ日数
3. 傾向に基づき、キーワードを**REMOVE候補**(ノイズ率高・紐付きスコアほぼ0)/ **KEEP(良好)** / **WATCH(データ不足)** に分類する
4. 結果と、REMOVE候補の具体的な誤ヒット例(`keyword_analysis/<date>.md`から抽出)を`footprints/sumobiji/keyword_analysis/latest_report.md`に書き出す

### ステップB: 提案(ホスト側でClaude Codeを起動、追加API不要)

Claude Code自体はコンテナ化しない方針(`CLAUDE.md`)のため、ステップBは**ホスト側**で`claude` CLIを非対話モード(`claude -p`)で呼び出す。

1. `latest_report.md`と`keyword_scores.json`をClaude自身に読ませ、REMOVE候補について具体的な改善案(削除/言い換え/分割)とその理由を検討させる
2. あわせて、**評価基準・閾値自体の妥当性**も見てもらう(例: ノイズ率50%・紐付きスコア0付近という閾値が実データの分布に対して適切か、ノイズ率とアイデア紐付きスコアの重み付け・組み合わせ方をもっと良くできないか)。妥当なら現状維持、改善余地があれば`tune_keywords.py`の集計ロジック・閾値の変更案を提案してもらう
3. 結果をターミナルに出力する(この時点では`config/keywords.py`も`tune_keywords.py`も編集しない)
4. ユーザーが提案を見て納得すれば、改めてインタラクティブなClaude Codeセッションで「この提案通りに直して」と依頼し、通常のコミットとして反映する(`-p`の非対話1発呼び出しでアプリコードを自動編集させない。人間の確認を挟む)

### Makefile

footprintsはGitHub Actionsがリモートに直接pushするため、ローカルクローンは古い可能性がある。`make keyword`実行時は必ず**最初に`git pull`**してから集計する(`/review-ideas`側にも同様の注意を追記する)。

```makefile
keyword:
	git -C $(dir $(FOOTPRINTS_DIR)) pull
	@make up
	@sleep 2
	docker compose exec workspace bash -c "python tools/tune_keywords.py"
	@make down
	claude -p "footprints/sumobiji/keyword_analysis/latest_report.md と keyword_scores.json を読んで、\
(1) REMOVE候補のキーワードについて具体的な改善案(削除/言い換え/分割)と理由、\
(2) 現在の評価基準・閾値(ノイズ率50%、アイデア紐付きスコア0付近など)が実データに対して妥当か、\
改善余地があれば tune_keywords.py の集計ロジック・閾値の変更案も提案してください。\
config/keywords.py・tune_keywords.pyは編集しないでください。"
```

## `/review-ideas`との関係

- `/review-ideas`は、`reviewed/<date>.json`が存在しない日付のみを対象にする既存ロジックをそのまま使う。GitHub Actionsが自動精査した日は自然にスキップされる
- `IdeaReview`に`reviewed_by`フィールド("gemini" / "claude")を追加し、Discord通知・レポートでどちらの評価か区別できるようにする

## 影響範囲

- `DailyController.run()`にステップが2つ増える(アイデア精査・キーワード評価)
- 新規モジュール: `service/review_service.py`, `repository/review_archive_repository.py`, `service/keyword_analysis_service.py`, `repository/keyword_score_repository.py`, `model/idea_review.py`
- 既存の収集・ドラフト生成・通知フローは変更しない
- `config/keywords.py`は分析結果の提示のみ行い、自動編集はしない
