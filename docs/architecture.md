# architecture.md (技術仕様書)

## テクノロジースタック

| 項目 | 選定 | 理由 |
|---|---|---|
| 言語 | Python 3.11 | データ処理・LLM連携のライブラリが豊富。`~/projects/ikigai`と合わせる |
| 依存管理 | Poetry (`pyproject.toml` / `poetry.lock`) | 既存プロジェクト(`ikigai`)との一貫性 |
| HTTPクライアント | `requests` | シンプルで標準的 |
| LLM SDK | `google-genai` | Gemini APIの現行の公式統一SDK(旧`google-generativeai`は非推奨) |
| LLMモデル | Gemini Flash系無料枠モデル | 実装時に無料枠対象モデル名を公式ドキュメントで確認して確定 |
| 実行基盤 | GitHub Actions (schedule: cron) | 無料枠内で完結し、常時稼働サーバーが不要。`~/projects/go/yt-notifier`と同じ運用パターン |
| 通知先 | Discord Webhook | 追加のBotホスティング不要 |
| データ永続化 | 別リポジトリ`footprints`(GitHub) | 個人のデータアーカイブ方針に合わせ、収集データ・既読ID・アイデア履歴はすべて`footprints/sumobiji/`配下に保存する。本リポジトリにはデータを一切コミットしない |
| 開発環境 | Docker (multi-stage) + docker-compose + devcontainer | `~/projects/ikigai`と同じ構成。ローカル環境差異を排除 |

## アプリケーション構成(Controller / Service / Repository)

`~/projects/go/yt-notifier`の構成をPythonに翻訳したレイヤードアーキテクチャを採用する(詳細は`functional-design.md`参照)。

```
src/
├── main.py                 # DI配線・起動のみ
├── config/                 # 環境変数・キーワード定義のロード
├── controller/              # フェーズ制御(ロジックを持たない)
├── service/                 # ビジネスロジック
├── repository/               # 外部I/O実装(API・footprintsファイル)
├── notifier/                 # Discord Webhook HTTP通信
└── model/                    # データクラス定義
```

依存方向: `controller → service → repository`、`notifier`は`service`からのみ利用。

## 開発ツールと手法

- 依存管理: Poetry
- リンタ/フォーマッタ: `ruff`(lint + format)、`mypy`(型チェック)
- テスト: `pytest`、`pytest-mock`、`pytest-cov`
- コンテナ: `infra/docker/python/Dockerfile`(multi-stageビルド: builderでpoetry installしsite-packagesのみ最終イメージにコピー)
- ローカル実行: `docker-compose.yml` + `Makefile`(`make up` / `make run` / `make test` / `make exec`)
- devcontainer: `.devcontainer/`配下にVSCode用のdocker-compose設定を用意(`ikigai`と同様の構成)

## 外部サービスとの連携

| サービス | 用途 | 認証方式 | 無料枠・制約 |
|---|---|---|---|
| Hacker News (Algolia API) | 投稿検索 | 不要 | レート制限は緩やか、商用利用も可 |
| Bluesky (AT Protocol) | 投稿検索 | アプリパスワード認証(`BLUESKY_HANDLE`/`BLUESKY_APP_PASSWORD`) | 2026年9月以降`searchPosts`は認証必須。無料アカウントで利用可 |
| Gemini API | LLM分析 | APIキー(`GEMINI_API_KEY`) | 無料枠は日次リクエスト数に制限あり。モデルにより無料枠対象外のものがあるため注意 |
| Discord | 結果通知 | Webhook URL(`DISCORD_WEBHOOK_URL`) | 無料、レート制限は緩やか |
| GitHub Actions | 定期実行 | リポジトリSecrets | 個人利用なら無料枠で十分 |
| footprints (GitHub) | データ永続化(別リポジトリ) | Personal Access Token(`FOOTPRINTS_TOKEN`) | `yt-notifier`と同じ方式。`actions/checkout`でPAT指定しcheckout、変更をcommit & push |

## footprints連携の実装方針

`~/projects/go/yt-notifier`の`.github/workflows/notify.yml`と同じパターンを踏襲する:

1. GitHub Actionsワークフロー内で、本リポジトリに加えて`footprints`リポジトリを`actions/checkout`で`footprints/`パスにcheckoutする(`token: ${{ secrets.FOOTPRINTS_TOKEN }}`)
2. アプリケーションは`footprints/sumobiji/`配下のファイルを直接読み書きする(環境変数`FOOTPRINTS_DIR`でパスを渡す)
3. 実行後、`footprints`ディレクトリで`git diff --quiet`により差分がある場合のみ、`GIT_AUTHOR_NAME`/`GIT_AUTHOR_EMAIL`(Secrets)を設定してcommit & pushする
4. ローカル開発時は、`docker-compose.yml`で`${FOOTPRINTS_DIR}`(ローカルの`~/projects/footprints/sumobiji`)をコンテナにbindマウントし、同じコードパスで読み書きできるようにする

## 技術的制約と要件

- **Gemini無料枠のレート制限**: 1日1回の実行であれば十分収まる想定。新規投稿が多い日でも1回のAPI呼び出しにまとめる
- **Bluesky認証の有効期限**: `createSession`で取得したアクセストークンは毎回の実行で再取得し、永続化しない
- **footprintsへの書き込み権限**: `FOOTPRINTS_TOKEN`は`footprints`リポジトリへの書き込み権限を持つPATとして、sumobijiリポジトリのSecretsに登録する(最小権限: 対象リポジトリのみ)
- **部分的失敗への耐性**: いずれかのデータソースのAPI呼び出しが失敗しても、他のソースの処理とDiscord通知は継続する(例外を握りつぶしてログに記録し、空リストとして扱う)
- **シークレット管理**: すべての認証情報は環境変数経由(ローカルは`.env`、本番はGitHub Secrets)で渡し、コードにハードコードしない

## パフォーマンス要件

- 1日1回のバッチ処理であり、リアルタイム性は不要
- GitHub Actionsの1回の実行が数分以内に完了すること
