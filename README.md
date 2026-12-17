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

## Stage2: ローカルでのビジネスアイデア精査(`/review-ideas`)

`analyzer_service`(Gemini)が出したドラフトアイデアは、市場トレンド適合性や実現可能性を検証していない。
追加のAPI課金なしに精査するため、ローカルのClaude Code自身に二段階目の精査をさせる。

1. `.env`に`DISCORD_REVIEW_WEBHOOK_URL`(ドラフト用とは別のDiscord Webhook)を設定する
2. Claude Codeをこのリポジトリで起動し、`/review-ideas`を実行する
3. 未精査の`footprints/sumobiji/ideas/<date>.json`を読み、採点・批評した結果を別チャンネルに投稿し、`footprints/sumobiji/reviewed/<date>.json`に記録する

この手順はGitHub Actionsには組み込まない(ローカル専用、手動トリガー)。詳細は`.claude/commands/review-ideas.md`を参照。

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
