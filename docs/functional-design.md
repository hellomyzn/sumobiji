# functional-design.md (機能設計書)

## システム構成図

```mermaid
graph TD
    Cron[GitHub Actions cron<br/>毎日1回] --> Checkout[footprintsリポジトリをcheckout<br/>PAT認証]
    Checkout --> Main[src/main.py<br/>DI配線・起動]
    Main --> Controller[controller/daily_controller.py<br/>フェーズ制御]
    Controller --> Collector[service/collector_service.py]
    Collector --> HN[repository/hackernews_repository.py]
    Collector --> BS[repository/bluesky_repository.py]
    HN --> Collected[収集した投稿一覧]
    BS --> Collected
    Collected --> SeenRepo[repository/seen_post_repository.py<br/>既読ID突合・重複除外]
    SeenRepo --> SeenFile[(footprints/sumobiji/seen/&lt;source&gt;.json)]
    Collected --> RawRepo[repository/raw_archive_repository.py]
    RawRepo --> RawFile[(footprints/sumobiji/raw/&lt;source&gt;/&lt;date&gt;.jsonl)]
    Controller --> New{新規投稿あり?}
    New -- No --> Skip[何もせず終了]
    New -- Yes --> Analyzer[service/analyzer_service.py<br/>Gemini API 無料枠で分析]
    Analyzer --> Ideas[ビジネスアイデア一覧]
    Ideas --> IdeaRepo[repository/idea_archive_repository.py]
    IdeaRepo --> IdeaFile[(footprints/sumobiji/ideas/&lt;run_at&gt;.json)]
    Ideas --> NotifyService[service/notify_service.py]
    NotifyService --> DiscordNotifier[notifier/discord_notifier.py]
    DiscordNotifier --> Discord[(DISCORD_WEBHOOK_URL)]
    Ideas --> ReviewService[service/review_service.py<br/>Gemini呼び出し2回目]
    ReviewService --> ReviewRepo[repository/review_archive_repository.py]
    ReviewRepo --> ReviewFile[(footprints/sumobiji/reviewed/&lt;run_at&gt;.json)]
    ReviewService --> ReviewNotify[(DISCORD_REVIEW_WEBHOOK_URL)]
    Collected --> KeywordService[service/keyword_analysis_service.py<br/>Gemini呼び出し3回目]
    ReviewService --> KeywordService
    KeywordService --> KeywordRepo[repository/keyword_score_repository.py]
    KeywordRepo --> KeywordFile[(footprints/sumobiji/keyword_analysis/)]
    KeywordService --> KeywordNotify[(DISCORD_KEYWORD_WEBHOOK_URL)]
    Controller --> Commit[footprintsへcommit & push<br/>PAT認証]
```

## 処理フロー

1. GitHub Actionsのcronが起動し、本リポジトリと`footprints`リポジトリ(PAT認証)の両方をcheckoutする
2. `src/main.py`が依存関係を組み立て、`controller/daily_controller.py`を呼び出す
3. `daily_controller`が`collector_service`を呼び出し、各`repository`(`hackernews_repository`, `bluesky_repository`)の`fetch()`を集約する
4. `collector_service`が`seen_post_repository`経由で`footprints/sumobiji/seen_ids.json`の既読IDと突合し、新規投稿のみを抽出する
5. 新規投稿が0件なら、LLM呼び出し・Discord通知を行わず終了する(ただし`footprints`へのコミットは既読ID更新がなければスキップ)
6. 新規投稿があれば、`analyzer_service`がGemini APIに投稿一覧を渡し、構造化されたアイデア一覧を取得する
7. `idea_archive_repository`がアイデア一覧を`footprints/sumobiji/ideas/<run_at>.json`(+人が読みやすいMarkdown版)として保存する。`run_at`は実行時刻(秒まで)で、同日に複数回実行しても実行ごとに別ファイルになる
8. `notify_service`がアイデア一覧をDiscord向けのメッセージ形式に整形し、`notifier/discord_notifier.py`がWebhook送信する
9. `review_service`がGemini APIにドラフトアイデア一覧(元ネタの投稿本文つき)を渡し、採点(トレンド適合性・実現可能性・需要の根拠・差別化、各1〜5点)と判定(pursue/maybe/drop)を取得する。結果は`review_archive_repository`が同じ`run_at`で`footprints/sumobiji/reviewed/<run_at>.json`に保存し、`DISCORD_REVIEW_WEBHOOK_URL`に通知する(実行ごとに毎回レビューする。同日の既存レビューがあってもスキップしない)
10. `keyword_analysis_service`が、収集投稿を`matched_keywords`でグルーピングし、キーワードごとにサンプルをGeminiでノイズ判定(relevant/ambiguous/noise)する。あわせて、9.の精査結果の`source_urls`と突合し、キーワードごとの「アイデア紐付きスコア」をコード側で算出する
11. `keyword_score_repository`が日次スナップショット(`keyword_analysis/<date>.json|.md`)と累積データ(`keyword_analysis/keyword_scores.json`)を保存し、`DISCORD_KEYWORD_WEBHOOK_URL`に通知する
12. `seen_post_repository`が新規投稿のIDを既読リストに追加し、`footprints/sumobiji/seen/<source>.json`を更新する(30日より古いIDは削除)
13. GitHub Actionsのワークフローが、`footprints`ディレクトリ内の差分をcommit & pushする

## データ永続化の方針

- 本リポジトリ(`sumobiji`)にはソースコードのみを置き、収集データ・既読ID・生成されたアイデア履歴は一切コミットしない
- すべての永続データは別リポジトリ`footprints`配下の`sumobiji/`ディレクトリに書き込む(個人のデータアーカイブリポジトリとして一元管理する既存方針に合わせる)
- ローカル開発時は`docker-compose.yml`で`footprints/sumobiji/`をコンテナにbindマウントし、CI(GitHub Actions)では`actions/checkout`で`footprints`リポジトリを別パスにcheckoutしてから読み書きする

### footprints配下のディレクトリ構成(ソース追加に強い設計)

データソースは今後増える前提(Threads, X, Instagramなど)であり、かつソースごとに取得できるデータ項目(スキーマ)は異なる。そのため、**ソース名を軸にしたディレクトリ分割**とし、新しいソースを追加してもファイルを共有せず済むようにする。

```
footprints/sumobiji/
├── seen/                      # ソースごとの既読ID管理(重複除外専用、最小限の情報のみ)
│   ├── hackernews.json        # {"<id>": "<処理日 YYYY-MM-DD>", ...}
│   └── bluesky.json
├── raw/                       # ソースごとの生データアーカイブ(そのソース固有のスキーマで保存)
│   ├── hackernews/
│   │   └── 2026-12-17.jsonl   # その日に新規収集した投稿(HN固有フィールド: points, num_comments等も保持)
│   └── bluesky/
│       └── 2026-12-17.jsonl   # Bluesky固有フィールド(author handle, like_count等)も保持
├── ideas/                      # LLM分析結果(ドラフト)の履歴(ソース非依存・共通フォーマット)
│   ├── 2026-12-17T09-00-00.json   # ファイル名は実行時刻(run_at)。同日複数回実行でも別ファイル
│   └── 2026-12-17T09-00-00.md
├── reviewed/                   # アイデア精査結果(Gemini自動 or /review-ideas手動)
│   └── 2026-12-17T09-00-00.json   # 対応するideasファイルと同じrun_atで紐付く
└── keyword_analysis/           # キーワード評価(日次スナップショット+累積)
    ├── 2026-12-17.json
    ├── 2026-12-17.md
    └── keyword_scores.json     # キーワードごとの時系列累積データ(週次キーワードチューニングの入力)
```

- `seen/<source>.json`: 重複除外だけに使う最小限のID台帳。ソースごとに別ファイルにすることで、1ソースの障害や肥大化が他ソースに影響しない
- `raw/<source>/<date>.jsonl`: パイプライン共通の`CollectedPost`(id, source, text, url, created_at)だけでなく、各`repository`が取得できた**そのソース固有の生データ**をそのまま1行1JSONで保存する。将来「HNのpoints数で足切りする」「Blueskyのいいね数を重みにする」といった分析を行う際も、再取得せずこのアーカイブから遡れる
- `ideas/<run_at>.json` / `.md`: ソースをまたいで統合されたLLM分析結果。ファイル名は実行時刻(`run_at`、秒まで)で、同日に複数回実行しても実行ごとに別ファイルになる。ソースが増えてもこのフォーマットは変わらない
- 新しいソース(例: `threads`)を追加する場合、`seen/threads.json`と`raw/threads/`を新設するだけでよく、既存ソースのファイル・スキーマには一切影響しない

## データモデル

### 収集した投稿 (`model/post.py` の `CollectedPost`)

| フィールド | 型 | 説明 |
|---|---|---|
| `id` | str | ソース内で一意な投稿ID(例: HNの`objectID`、BlueskyのURI) |
| `source` | str | `"hackernews"` または `"bluesky"` |
| `text` | str | 投稿本文・タイトル |
| `url` | str | 元投稿へのリンク |
| `created_at` | str (ISO8601) | 投稿日時 |

### 既読ID永続化 (`footprints/sumobiji/seen/<source>.json`)

```json
{
  "<id>": "<処理した日付 YYYY-MM-DD>"
}
```

- ソースごとに別ファイル(`seen/hackernews.json`, `seen/bluesky.json`, ...)として保存する
- 日付を値として保持し、読み込み時に30日より古いエントリを削除することでファイル肥大化を防ぐ

### ソース別生データアーカイブ (`footprints/sumobiji/raw/<source>/<date>.jsonl`)

- その日に新規収集した投稿を1行1JSONで追記する(JSON Lines形式)
- 共通フィールド(`id`, `source`, `text`, `url`, `created_at`)に加え、各`repository`が取得できたソース固有のフィールド(例: HNの`points`・`num_comments`、Blueskyの`author_handle`・`like_count`)もそのまま保持する
- このアーカイブはパイプラインの処理対象ではなく、将来の再分析・バックフィル用の記録である

### LLM分析結果 (`model/idea.py` の `BusinessIdea`)

| フィールド | 型 | 説明 |
|---|---|---|
| `pain_point` | list[str] | 投稿から読み取れる課題・ペイン(Discordで箇条書き表示するため1項目1文の配列) |
| `idea` | str | 提案するスモールビジネスアイデア(1行) |
| `validation_step` | list[str] | 初期の検証方法(1項目1文の配列) |
| `source_urls` | list[str] | 元ネタとなった投稿のURL |

Discord通知は1メッセージに全アイデアを詰め込まず、ヘッダー1通+アイデアごとに1通の複数メッセージに分けて送信する(`#`/`###`の見出しと箇条書きで構成)。

### アイデア履歴アーカイブ (`footprints/sumobiji/ideas/<run_at>.json` / `.md`)

- JSON: `BusinessIdea`のリストをそのまま配列で保存(機械可読、将来の再分析・集計用)
- Markdown: 同じ内容を人間が読みやすい形式(見出し+箇条書き)で保存し、Obsidian等でも閲覧できるようにする

### アイデア精査結果 (`model/idea_review.py` の `IdeaReview`)

| フィールド | 型 | 説明 |
|---|---|---|
| `idea` / `pain_point` / `validation_step` / `source_urls` | - | 元の`BusinessIdea`から転記 |
| `scores` | `ReviewScores` | `trend_fit` / `feasibility` / `demand_evidence` / `differentiation`(各1〜5)。`total`プロパティで合計(最大20)を返す |
| `verdict` | str | `"pursue"` / `"maybe"` / `"drop"` |
| `reasoning` | str | 批評(2〜3文) |
| `reviewed_by` | str | `"gemini"`(自動)または`"claude"`(`/review-ideas`手動) |

### キーワード評価 (`model/keyword_stat.py` の `KeywordStat`)

| フィールド | 型 | 説明 |
|---|---|---|
| `keyword` | str | `config/keywords.py`のキーワード |
| `hit_count` | int | その日のヒット件数 |
| `noise_rate` | float | サンプル判定における`noise`の割合(0.0〜1.0) |
| `idea_link_score` | float | そのキーワードの投稿が紐付いた`IdeaReview.total_score`の平均(紐付きなしは0) |

`footprints/sumobiji/keyword_analysis/keyword_scores.json`には、キーワードごとに`{date, hit_count, noise_rate, idea_link_score}`の配列が日々追記され、時系列で推移を追える。

## 検索クエリ設計(ペイン探索のキーワード戦略)

単に最新投稿を取得するのではなく、「課題・不満・欲求」を直接表す定型表現をキーワードとして検索することで、スモールビジネスのヒントになりやすい投稿を狙って収集する。

キーワードは`src/config/keywords.py`に一覧として定義し、コード変更なしで追加・調整できるようにする。各`repository`の`fetch()`は、このキーワードリストを1件ずつ検索し、結果をまとめて返す。

### Hacker News向けキーワード(英語、起業・プロダクト文脈)

- `"I wish there was"` / `"is there a tool that"` / `"looking for a way to"`
- `"so annoying"` / `"so frustrating"`
- `"no good tool for"` / `"no good solution for"`
- `"someone should build"` / `"someone should make"`

### Bluesky向けキーワード(日本語、生活者・事業者の不満文脈)

- `"が不便"` / `"が面倒"` / `"がめんどくさい"`
- `"に困ってる"` / `"に困ってます"` / `"に困った"`
- `"誰か作って"` / `"こういうのが欲しい"`
- `"いいサービスない"` / `"いいアプリない"`

### 運用ルール

- 1回の実行で各ソースにつき全キーワードを順番に検索する(キーワード数が少量のため、無料枠の範囲内に収まる)
- キーワードリストは今後の運用結果を見ながら`src/config/keywords.py`を編集するだけで調整できる(コードロジックの変更は不要)
- 同一投稿が複数キーワードにヒットした場合は`id`で重複排除してから`seen_post_repository`に渡す

## コンポーネント設計(Controller / Service / Repository)

`~/projects/go/yt-notifier`の構成に合わせ、依存方向を一方向に保つレイヤードアーキテクチャを採用する。

```
controller → service → repository
                ↓
            notifier
```

- `controller/`: フェーズ制御のみ。ロジックは持たず、serviceを順に呼び出す
- `service/`: ビジネスロジック(収集集約・重複除外の呼び出し・LLM分析・通知メッセージ組み立て)
- `repository/`: 外部I/Oの実装(HTTP API呼び出し、footprintsファイルの読み書き)。インターフェース(Pythonでは`Protocol`)経由でserviceに注入し、テスト時はモックに差し替え可能にする
  - `seen_post_repository.py`: `seen/<source>.json`の読み書き(重複除外専用)
  - `raw_archive_repository.py`: `raw/<source>/<date>.jsonl`への生データ追記(ソース固有フィールドを保持)
  - `idea_archive_repository.py`: `ideas/<run_at>.json` / `.md`への分析結果保存
  - `review_archive_repository.py`: `reviewed/<run_at>.json`への精査結果保存
  - `keyword_score_repository.py`: `keyword_analysis/<date>.json|.md`(日次)・`keyword_scores.json`(累積)への保存
- `notifier/`: Discord Webhook HTTP通信の詳細。`service`からのみ利用され、`repository`とは交差しない
- `model/`: `CollectedPost` / `BusinessIdea` / `IdeaReview` / `KeywordStat` などのデータクラス定義

将来のデータソース追加(`repository/threads_repository.py`, `repository/x_repository.py`)は、既存の`fetch()`インターフェースを実装するだけで`service`層への変更を最小限にできる。

## Stage2: アイデア精査 (`review_service` / `/review-ideas`)

`analyzer_service`(Gemini)が生成するドラフトアイデアは、そのままでは市場トレンド適合性・実現可能性・需要の根拠を検証していない。これを精査するStage2は、**毎日自動(Gemini)**を基本とし、**ローカルClaude Code(`/review-ideas`)を手動フォールバック**として併用する。

### 自動精査(`service/review_service.py`、毎日・GitHub Actions)

- **入力**: その実行で生成されたドラフトアイデア一覧 + 元ネタの投稿本文(`CollectedPost.text`)
- **処理**: Gemini APIに1回のプロンプトでまとめて渡し、4観点(トレンド適合性・実現可能性・需要の根拠・差別化、各1〜5点)で採点、総合判定(pursue/maybe/drop)と批評を取得する
- **出力**: `DISCORD_REVIEW_WEBHOOK_URL`へ、ヘッダー1通+アイデアごとに1通(スコア降順)で通知する
- **記録**: `footprints/sumobiji/reviewed/<run_at>.json`(`reviewed_by: "gemini"`)。`run_at`はドラフト生成時と同じ実行時刻で、ドラフト保存ファイルと1:1で紐付く。実行のたびに必ずレビューする(同日の既存レビューがあってもスキップしない)

### 手動フォールバック(`/review-ideas`、ローカルClaude Code)

- **トリガー**: ユーザーが手動で`/review-ideas`(`.claude/commands/review-ideas.md`)を実行する。GitHub Actionsには組み込まない
- **入力**: `footprints/sumobiji/ideas/*.json`のうち、同じファイル名(`run_at`)の`footprints/sumobiji/reviewed/*.json`が存在しないもの(=自動精査が失敗した、または未精査の実行)。実行前に`footprints`を`git pull`してから判定する
- **処理**: 追加のLLM API呼び出しは行わず、Claude Code自身の推論で採点し、`source_urls`の一部を`WebFetch`で確認してグラウンディングする
- **記録**: 同じく`footprints/sumobiji/reviewed/<run_at>.json`(`reviewed_by: "claude"`)

## Stage3: キーワード精度評価 (`service/keyword_analysis_service.py`、毎日・GitHub Actions)

`config/keywords.py`の各キーワードが「ノイズを拾っていないか」「実際に採用されたアイデアに繋がっているか」を継続的に評価する。

- **入力**: その日収集した投稿(`matched_keywords`付き) + Stage2の精査結果(`IdeaReview`)
- **処理**:
  1. 投稿を`matched_keywords`でグルーピングし、キーワードごとに最大10件サンプリングしてGeminiに`relevant`/`ambiguous`/`noise`を判定させ、ノイズ率を算出する
  2. キーワードでヒットした投稿のURLが、Stage2の`IdeaReview.source_urls`に含まれるかをコード側で判定し、該当する`total_score`の平均を「アイデア紐付きスコア」とする(紐付きがなければ0)
- **出力**: `DISCORD_KEYWORD_WEBHOOK_URL`へ、「要注意」(ノイズ率高 or 紐付きスコア0)/「良好」に分けて1通で通知する
- **記録**: `footprints/sumobiji/keyword_analysis/<date>.json|.md`(日次スナップショット)と`keyword_analysis/keyword_scores.json`(キーワードごとの時系列累積。過去分は上書きしない)

## Stage4: 週次キーワードチューニング (`service/keyword_tuning_service.py`、週1回・GitHub Actions)

`make keyword`(ローカルDocker起動+ホスト側`claude -p`)は手順が重く廃止した。Stage3が毎日蓄積する`keyword_scores.json`をもとに、週1回Geminiがキーワードの見直し要否を自動判断し、対応が必要な場合のみGitHub Issueを自動作成する。

- **トリガー**: `.github/workflows/keyword-tuning.yml`の週次cron(毎週月曜09:00 JST)+ `workflow_dispatch`
- **入力**: `footprints/sumobiji/keyword_analysis/keyword_scores.json`(累積データ)+ `config/keywords.py`の現行キーワード一覧(0ヒットのキーワードも検討対象にするため)
- **処理**: `KeywordTuningService`がGeminiに累積データと現行キーワード一覧をそのまま渡し、REMOVE候補(削除/言い換え/分割の具体案)・様子見・良好への分類と、全体としての対応要否(`action_required`)を構造化JSONで取得する。固定閾値による機械的分類は行わない
- **Issue作成**: `action_required=true`の場合のみ、`GithubIssueRepository`がGitHub REST API(`GITHUB_TOKEN`)で`keyword-tuning`ラベル付きのIssueを作成する(テンプレートは`.steering/20261218-keyword-tuning-routine/requirements.md`参照)
- **通知**: 既存の`DISCORD_KEYWORD_WEBHOOK_URL`に、週次であることが分かる見出しで結果を通知する。Issueを作成した場合はそのURLと要約を含める
- **人間の承認**: Issue作成後は通常の`.steering`フロー(requirements→design→tasklist)を経てから`config/keywords.py`を編集する(自動編集はしない)

```mermaid
sequenceDiagram
    participant Cron as GitHub Actions (週次cron)
    participant Footprints as footprints repo
    participant Service as keyword_tuning_service
    participant Gemini as Gemini API
    participant GH as GitHub Issues API
    participant Discord as Discord (KEYWORD webhook)

    Cron->>Footprints: checkout (読み取りのみ)
    Cron->>Service: 実行
    Service->>Footprints: keyword_scores.json を読み込み
    Service->>Gemini: 生データ+現行キーワード一覧をプロンプトで送信
    Gemini-->>Service: 構造化JSON(action_required, summary, remove_candidates, watch, keep)
    alt action_required == true
        Service->>GH: Issue作成(keyword-tuningラベル, テンプレート本文)
        GH-->>Service: Issue URL
    end
    Service->>Discord: 週次評価結果を通知(Issue作成時はURL+要約を含む)
```
