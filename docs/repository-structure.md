# repository-structure.md (リポジトリ構造定義書)

## フォルダ・ファイル構成

```
sumobiji/
├── .github/
│   └── workflows/
│       ├── daily.yml              GitHub Actions ワークフロー(毎日cron)
│       └── keyword-tuning.yml     GitHub Actions ワークフロー(週次cron、キーワードチューニング)
├── .steering/                     作業単位のステアリングドキュメント
├── docs/                           永続的ドキュメント
├── .devcontainer/                  VSCode Dev Container定義(ikigai方式)
├── infra/
│   └── docker/
│       └── python/
│           └── Dockerfile          ローカル開発用コンテナ(multi-stage)
├── src/                            Pythonアプリケーション本体
│   ├── main.py                     日次パイプラインのエントリポイント・DI配線
│   ├── main_keyword_tuning.py      週次キーワードチューニングのエントリポイント・DI配線
│   ├── config/
│   │   ├── settings.py             環境変数ローダー(.env)。`Settings`(日次)/`KeywordTuningSettings`(週次)
│   │   └── keywords.py             検索キーワード定義(Git管理)
│   ├── controller/
│   │   ├── daily_controller.py     フェーズ制御(収集→分析→精査→キーワード評価→通知)
│   │   └── keyword_tuning_controller.py  フェーズ制御(集計→Gemini提案→Issue作成→通知)
│   ├── service/
│   │   ├── collector_service.py    複数repositoryからの収集集約+重複除外
│   │   ├── analyzer_service.py     Gemini分析(ドラフトアイデア生成)
│   │   ├── review_service.py       Gemini精査(採点・pursue/maybe/drop判定)
│   │   ├── keyword_analysis_service.py  キーワードのノイズ率・アイデア紐付きスコア算出
│   │   ├── keyword_tuning_service.py    週次・Geminiによるキーワード見直し提案生成
│   │   └── notify_service.py       通知メッセージ組み立て
│   ├── repository/
│   │   ├── hackernews_repository.py        Hacker News Algolia API(認証不要)
│   │   ├── bluesky_repository.py           Bluesky searchPosts(アプリパスワード認証)
│   │   ├── seen_post_repository.py         footprints/sumobiji/seen/<source>.json
│   │   ├── raw_archive_repository.py       footprints/sumobiji/raw/<source>/<date>.jsonl
│   │   ├── idea_archive_repository.py      footprints/sumobiji/ideas/<run_at>.json|.md
│   │   ├── review_archive_repository.py    footprints/sumobiji/reviewed/<run_at>.json
│   │   ├── keyword_score_repository.py     footprints/sumobiji/keyword_analysis/
│   │   └── github_issue_repository.py      GitHub REST API(Issue作成、`GITHUB_TOKEN`)
│   ├── notifier/
│   │   └── discord_notifier.py     Discord Webhook HTTPクライアント
│   ├── model/
│   │   ├── post.py                 CollectedPost
│   │   ├── idea.py                 BusinessIdea
│   │   ├── idea_review.py          IdeaReview, ReviewScores
│   │   ├── keyword_stat.py         KeywordStat
│   │   └── keyword_tuning_result.py  KeywordTuningResult, RemoveCandidate, WatchKeyword, KeepKeyword
│   ├── tools/
│   │   └── check_settings.py       make check: 設定・認証情報の疎通確認
│   ├── tests/                      pytest(dockerの./srcマウント対象に含めるためsrc配下に置く)
│   │   ├── service/
│   │   └── repository/
│   ├── pyproject.toml
│   └── poetry.lock
├── docker-compose.yml
├── Makefile
├── .env.template
├── .gitignore
└── CLAUDE.md
```

## ディレクトリの役割

| ディレクトリ | 役割 |
|---|---|
| `src/main.py` | DIの配線と起動のみ。ロジックを持たない |
| `src/config/` | 環境変数・キーワードリストのロード。外部設定の境界 |
| `src/controller/` | 収集→重複除外→分析→通知のフェーズ制御。serviceを呼び出すだけ |
| `src/service/` | 収集集約・LLM分析・通知メッセージ組み立てのビジネスロジック |
| `src/repository/` | API呼び出し・footprintsファイルI/Oの実装 |
| `src/notifier/` | Discord HTTP通信の詳細。`service`からのみ利用 |
| `src/model/` | `CollectedPost`・`BusinessIdea`等のデータクラス定義 |
| `src/tests/` | `src/`と対応するディレクトリ構造でユニットテストを配置 |
| `docs/` | 永続的ドキュメント。設計方針が変わらない限り更新しない |
| `.steering/` | 作業ごとのステアリングドキュメント。完了後も履歴として保持 |
| `infra/docker/python/` | ローカル開発・CI共通のDockerイメージ定義 |

## footprints(別リポジトリ)側の構成

```
footprints/sumobiji/
├── seen/
│   ├── hackernews.json
│   └── bluesky.json
├── raw/
│   ├── hackernews/<date>.jsonl
│   └── bluesky/<date>.jsonl
├── ideas/
│   ├── <run_at>.json      # run_atは実行時刻(秒まで)。同日複数回実行でも別ファイル
│   └── <run_at>.md
├── reviewed/              # Stage2(自動Gemini or /review-ideas手動)の精査結果。対応するideasと同じrun_atで紐付く
│   └── <run_at>.json
└── keyword_analysis/      # Stage3 キーワード評価
    ├── <date>.json
    ├── <date>.md
    └── keyword_scores.json    # 累積(週次キーワードチューニングの入力)
```

## ファイル配置ルール

- `src/config/`以下に秘匿情報は置かない。APIキー・Webhook URL・footprints認証情報はすべて`.env`(ローカル)/ GitHub Secrets(CI)経由の環境変数で渡す
- `footprints/`配下のデータファイルは本リポジトリに一切コミットしない(`.gitignore`で`footprints/`チェックアウト先を除外)
- ドキュメントは`docs/`直下に配置し、サブディレクトリは作らない
- 図はすべて`docs/functional-design.md`内にMermaidで記載する
- テストファイルは`src/tests/`配下に`src/`と対応する構造で配置する(例: `src/service/collector_service.py` → `src/tests/service/test_collector_service.py`)
