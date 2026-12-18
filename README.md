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

## 週次キーワードチューニング(自動・GitHub Actions)

`config/keywords.py`の各キーワードが実際に役立っているか(ノイズが多くないか、ヒットがアイデアに繋がっているか)を、
毎週1回自動でチェックする(`.github/workflows/keyword-tuning.yml`)。`config/keywords.py`の自動編集はしない。

1. Stage3が日次で蓄積した`footprints/sumobiji/keyword_analysis/keyword_scores.json`をGeminiに渡し、
   REMOVE候補(削除/言い換え/分割の具体案)・様子見・良好への分類と、全体としての対応要否を判定する
2. 結果は毎回`DISCORD_KEYWORD_WEBHOOK_URL`に通知する(日次のStage3通知と区別できる見出し付き)
3. 対応が必要と判定された場合のみ、`keyword-tuning`ラベル付きのGitHub Issueを自動作成する(Discord通知にもURLを含める)
4. Issueを見て`config/keywords.py`を直す場合は、通常通り`.steering/`でrequirements→design→tasklistの承認を経てから編集する

ローカルで手動実行したい場合は`workflow_dispatch`からも起動できる。追加のSecretは不要(既存の`DISCORD_KEYWORD_WEBHOOK_URL`・`GEMINI_API_KEY`と、GitHub Actionsが自動発行する`GITHUB_TOKEN`を使う)。

## GitHub Actionsでの自動実行

リポジトリの Settings → Secrets and variables → Actions で以下を登録する。

| Secret名 | 内容 |
|---|---|
| `DISCORD_WEBHOOK_URL` | ドラフトアイデア通知先Webhook URL |
| `DISCORD_REVIEW_WEBHOOK_URL` | アイデア精査結果の通知先Webhook URL |
| `DISCORD_KEYWORD_WEBHOOK_URL` | キーワード評価結果の通知先Webhook URL |
| `DISCORD_ALERT_WEBHOOK_URL` | 実行履歴・エラー・リトライ通知専用のWebhook URL(運用監視用、他の通知とは別チャンネル推奨) |
| `GEMINI_API_KEY` | Gemini APIキー |
| `BLUESKY_HANDLE` | Blueskyのハンドル |
| `BLUESKY_APP_PASSWORD` | Blueskyのアプリパスワード |
| `FOOTPRINTS_TOKEN` | `footprints`リポジトリへの書き込み権限を持つPersonal Access Token |
| `FOOTPRINTS_AUTHOR_NAME` | footprintsへのコミット時に使う著者名 |
| `FOOTPRINTS_AUTHOR_EMAIL` | footprintsへのコミット時に使う著者メールアドレス |

Variables(任意): `GEMINI_MODEL`(未設定時は`gemini-flash-latest`)

登録後、Actionsタブから`Daily business idea digest`または`Weekly keyword tuning`を`workflow_dispatch`で手動実行して動作確認できる。`Weekly keyword tuning`のIssue作成自体には追加のSecret登録は不要(GitHub Actionsが自動発行する`GITHUB_TOKEN`を使う)が、`DISCORD_ALERT_WEBHOOK_URL`は両方のワークフローで必須。

### 実行履歴・エラー通知

両ワークフローとも、実行開始・正常終了時のサマリー・Gemini呼び出しのリトライ・ステップ失敗・実行クラッシュを`DISCORD_ALERT_WEBHOOK_URL`に通知する(他の通知とは別チャンネル)。Gemini呼び出しは`408`/`429`/`5xx`エラーの場合、最大3回まで指数バックオフでリトライする。

1日あたりのGemini呼び出しは3回(アイデア生成・精査・キーワード評価)+週1回(キーワードチューニング)で、無料枠(20 RPD)に対して十分余裕がある。
