# sumobiji

市場・SNS上の生の声からスモールビジネスのアイデアを毎日抽出し、Discordに通知するバッチジョブ。

## 構成

- データ収集: Hacker News (Algolia API) / Bluesky (searchPosts)
- 分析: Gemini API (無料枠)
- 通知: Discord Webhook
- データ永続化: 別リポジトリ [`footprints`](https://github.com/hellomyzn/footprints) の `sumobiji/` 配下
- 実行: GitHub Actions (毎日cron)

詳細設計は `docs/` を参照。

## ローカルセットアップ

### 1. 環境変数ファイルを作成

```bash
cp .env.template .env
```

`.env`を編集し、以下を設定する。

| 変数 | 取得方法 |
|---|---|
| `FOOTPRINTS_DIR` | ローカルの`footprints`リポジトリへのパス(例: `/Users/you/projects/footprints/sumobiji`) |
| `DISCORD_WEBHOOK_URL` | Discordのチャンネル設定 → 連携サービス → Webhook → 新しいWebhookを作成 |
| `GEMINI_API_KEY` | [Google AI Studio](https://aistudio.google.com/)でAPIキーを発行 |
| `BLUESKY_HANDLE` / `BLUESKY_APP_PASSWORD` | Blueskyで無料アカウントを作成し、設定 → アプリパスワードから発行 |

### 2. footprintsリポジトリにsumobiji用ディレクトリを用意

```bash
mkdir -p "$FOOTPRINTS_DIR"/{seen,raw,ideas}
```

### 3. 設定確認

環境変数・footprintsディレクトリの書き込み可否・Discord/Bluesky/Geminiの認証情報が有効かを
まとめてチェックできる(Geminiの無料枠クォータは消費しない)。

```bash
make check
```

### 4. コンテナをビルドして実行

```bash
make build
make run
```

### 5. テスト

```bash
make test
```

## GitHub Actionsでの自動実行

リポジトリの Settings → Secrets and variables → Actions で以下を登録する。

| Secret名 | 内容 |
|---|---|
| `DISCORD_WEBHOOK_URL` | Discord Webhook URL |
| `GEMINI_API_KEY` | Gemini APIキー |
| `BLUESKY_HANDLE` | Blueskyのハンドル |
| `BLUESKY_APP_PASSWORD` | Blueskyのアプリパスワード |
| `FOOTPRINTS_TOKEN` | `footprints`リポジトリへの書き込み権限を持つPersonal Access Token |
| `FOOTPRINTS_AUTHOR_NAME` | footprintsへのコミット時に使う著者名 |
| `FOOTPRINTS_AUTHOR_EMAIL` | footprintsへのコミット時に使う著者メールアドレス |

Variables(任意): `GEMINI_MODEL`(未設定時は`gemini-flash-latest`)

登録後、Actionsタブから`Daily business idea digest`を`workflow_dispatch`で手動実行して動作確認できる。
