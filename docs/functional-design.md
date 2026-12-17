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
    IdeaRepo --> IdeaFile[(footprints/sumobiji/ideas/YYYY-MM-DD.json)]
    Ideas --> NotifyService[service/notify_service.py]
    NotifyService --> DiscordNotifier[notifier/discord_notifier.py]
    DiscordNotifier --> Discord[(Discordチャンネル)]
    Controller --> Commit[footprintsへcommit & push<br/>PAT認証]
```

## 処理フロー

1. GitHub Actionsのcronが起動し、本リポジトリと`footprints`リポジトリ(PAT認証)の両方をcheckoutする
2. `src/main.py`が依存関係を組み立て、`controller/daily_controller.py`を呼び出す
3. `daily_controller`が`collector_service`を呼び出し、各`repository`(`hackernews_repository`, `bluesky_repository`)の`fetch()`を集約する
4. `collector_service`が`seen_post_repository`経由で`footprints/sumobiji/seen_ids.json`の既読IDと突合し、新規投稿のみを抽出する
5. 新規投稿が0件なら、LLM呼び出し・Discord通知を行わず終了する(ただし`footprints`へのコミットは既読ID更新がなければスキップ)
6. 新規投稿があれば、`analyzer_service`がGemini APIに投稿一覧を渡し、構造化されたアイデア一覧を取得する
7. `idea_archive_repository`がアイデア一覧を`footprints/sumobiji/ideas/YYYY-MM-DD.json`(+人が読みやすいMarkdown版)として保存する
8. `notify_service`がアイデア一覧をDiscord向けのメッセージ形式に整形し、`notifier/discord_notifier.py`がWebhook送信する
9. `seen_post_repository`が新規投稿のIDを既読リストに追加し、`footprints/sumobiji/seen_ids.json`を更新する(30日より古いIDは削除)
10. GitHub Actionsのワークフローが、`footprints`ディレクトリ内の差分(`seen_ids.json`・`ideas/`)をcommit & pushする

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
└── ideas/                      # LLM分析結果の履歴(ソース非依存・共通フォーマット)
    ├── 2026-12-17.json
    └── 2026-12-17.md
```

- `seen/<source>.json`: 重複除外だけに使う最小限のID台帳。ソースごとに別ファイルにすることで、1ソースの障害や肥大化が他ソースに影響しない
- `raw/<source>/<date>.jsonl`: パイプライン共通の`CollectedPost`(id, source, text, url, created_at)だけでなく、各`repository`が取得できた**そのソース固有の生データ**をそのまま1行1JSONで保存する。将来「HNのpoints数で足切りする」「Blueskyのいいね数を重みにする」といった分析を行う際も、再取得せずこのアーカイブから遡れる
- `ideas/<date>.json` / `.md`: ソースをまたいで統合されたLLM分析結果。ソースが増えてもこのフォーマットは変わらない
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

### アイデア履歴アーカイブ (`footprints/sumobiji/ideas/YYYY-MM-DD.json` / `.md`)

- JSON: `BusinessIdea`のリストをそのまま配列で保存(機械可読、将来の再分析・集計用)
- Markdown: 同じ内容を人間が読みやすい形式(見出し+箇条書き)で保存し、Obsidian等でも閲覧できるようにする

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
  - `idea_archive_repository.py`: `ideas/<date>.json` / `.md`への分析結果保存
- `notifier/`: Discord Webhook HTTP通信の詳細。`service`からのみ利用され、`repository`とは交差しない
- `model/`: `CollectedPost` / `BusinessIdea` などのデータクラス定義

将来のデータソース追加(`repository/threads_repository.py`, `repository/x_repository.py`)は、既存の`fetch()`インターフェースを実装するだけで`service`層への変更を最小限にできる。

## Stage2: ローカルClaude Codeによる精査 (`/review-ideas`)

`analyzer_service`(Gemini)が生成するドラフトアイデアは、市場トレンド適合性・実現可能性・需要の根拠を検証していない。追加のAPI課金をかけずに精査の質を上げるため、Stage1(自動・GitHub Actions)とは別に、Stage2としてローカルのClaude Code自身による手動精査ステップを設ける。

- **トリガー**: ユーザーが手動で`/review-ideas`(Claude Codeのスラッシュコマンド、`.claude/commands/review-ideas.md`)を実行する。GitHub Actionsには組み込まない
- **入力**: `footprints/sumobiji/ideas/<date>.json`のうち、`footprints/sumobiji/reviewed/<date>.json`が存在しない(未精査の)日付
- **処理**: 追加のLLM API呼び出しは行わず、Claude Code自身の推論で各アイデアを採点(トレンド適合性・実現可能性・需要の根拠・差別化)し、`source_urls`の一部を`WebFetch`で確認してグラウンディングする
- **出力**: ドラフト用とは別のDiscord Webhook(`DISCORD_REVIEW_WEBHOOK_URL`、ローカルの`.env`のみに設定)へ、1アイデア1メッセージで投稿する
- **記録**: `footprints/sumobiji/reviewed/<date>.json`に採点・判定・批評理由を保存し、これを精査済み判定にも使う(Discord投稿が成功した場合のみ書き込み、失敗時は再実行可能)
