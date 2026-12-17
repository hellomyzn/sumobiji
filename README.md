# sumobiji

市場・SNS上の生の声からスモールビジネスのアイデアを毎日抽出し、Discordに通知するバッチジョブ。

## 構成

毎日GitHub Actionsで以下を自動実行する(すべてGemini API無料枠):

1. データ収集: Hacker News (Algolia API) / Bluesky (searchPosts)
2. ドラフトアイデア生成(最大10個) → `DISCORD_WEBHOOK_URL`に通知
3. アイデア精査(採点・pursue/maybe/drop判定) → `DISCORD_REVIEW_WEBHOOK_URL`に通知
4. キーワード評価(ノイズ率・アイデア紐付きスコア) → `DISCORD_KEYWORD_WEBHOOK_URL`に通知

データ永続化は別リポジトリ [`footprints`](https://github.com/hellomyzn/footprints) の `sumobiji/` 配下で行う(本リポジトリにはデータをコミットしない)。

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
| `DISCORD_WEBHOOK_URL` | ドラフトアイデア通知先。Discordのチャンネル設定 → 連携サービス → Webhook → 新しいWebhookを作成 |
| `DISCORD_REVIEW_WEBHOOK_URL` | アイデア精査結果の通知先(別チャンネル推奨) |
| `DISCORD_KEYWORD_WEBHOOK_URL` | キーワード評価結果の通知先(別チャンネル推奨) |
| `GEMINI_API_KEY` | [Google AI Studio](https://aistudio.google.com/)でAPIキーを発行 |
| `BLUESKY_HANDLE` / `BLUESKY_APP_PASSWORD` | Blueskyで無料アカウントを作成し、設定 → アプリパスワードから発行 |

### 2. footprintsリポジトリにsumobiji用ディレクトリを用意

```bash
mkdir -p "$FOOTPRINTS_DIR"/{seen,raw,ideas,reviewed,keyword_analysis}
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

## `/review-ideas`: ローカルClaude Codeによる手動精査(フォールバック)

アイデア精査は毎日Geminiが自動実行するが、GitHub Actionsが失敗した日や、より深い人間判断が欲しい場合は
ローカルのClaude Codeで手動精査もできる。

1. Claude Codeをこのリポジトリで起動し、`/review-ideas`を実行する
2. 未精査の`footprints/sumobiji/ideas/<date>.json`(Geminiが既に精査済みの日付はスキップされる)を読み、
   採点・批評した結果を`DISCORD_REVIEW_WEBHOOK_URL`に投稿し、`footprints/sumobiji/reviewed/<date>.json`に記録する

詳細は`.claude/commands/review-ideas.md`を参照。追加のAPI呼び出しは発生しない。

## `make keyword`: キーワードリストのチューニング

`config/keywords.py`の各キーワードが実際に役立っているか(ノイズが多くないか、ヒットがアイデアに繋がっているか)を
確認し、改善案を得られる。`config/keywords.py`の自動編集はしない。

```bash
make keyword
```

1. **集計(Docker/Python、LLM不要)**: `footprints/sumobiji/keyword_analysis/keyword_scores.json`(累積データ)を集計し、
   キーワードを`REMOVE`候補 / `KEEP` / `WATCH`(データ不足)に分類して`latest_report.md`に出力する
2. **提案(ホスト側の`claude -p`、追加API不要)**: レポートを読んで、キーワードの改善案と、評価基準・閾値自体の妥当性をターミナルに提案する
3. 提案に納得したら、別途インタラクティブなClaude Codeセッションで`config/keywords.py`の編集を依頼し、通常のコミットとして反映する

実行前に`footprints`リポジトリを自動で`git pull`する(GitHub Actionsが直接pushしているため)。

## GitHub Actionsでの自動実行

リポジトリの Settings → Secrets and variables → Actions で以下を登録する。

| Secret名 | 内容 |
|---|---|
| `DISCORD_WEBHOOK_URL` | ドラフトアイデア通知先Webhook URL |
| `DISCORD_REVIEW_WEBHOOK_URL` | アイデア精査結果の通知先Webhook URL |
| `DISCORD_KEYWORD_WEBHOOK_URL` | キーワード評価結果の通知先Webhook URL |
| `GEMINI_API_KEY` | Gemini APIキー |
| `BLUESKY_HANDLE` | Blueskyのハンドル |
| `BLUESKY_APP_PASSWORD` | Blueskyのアプリパスワード |
| `FOOTPRINTS_TOKEN` | `footprints`リポジトリへの書き込み権限を持つPersonal Access Token |
| `FOOTPRINTS_AUTHOR_NAME` | footprintsへのコミット時に使う著者名 |
| `FOOTPRINTS_AUTHOR_EMAIL` | footprintsへのコミット時に使う著者メールアドレス |

Variables(任意): `GEMINI_MODEL`(未設定時は`gemini-flash-latest`)

登録後、Actionsタブから`Daily business idea digest`を`workflow_dispatch`で手動実行して動作確認できる。

1日あたりのGemini呼び出しは3回(アイデア生成・精査・キーワード評価)で、無料枠(20 RPD)に対して十分余裕がある。
