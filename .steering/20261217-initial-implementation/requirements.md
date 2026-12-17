# requirements.md (初回実装の要求)

## 今回の作業の要求内容

`docs/`で定義したMVPを実装する。具体的には以下を実装する。

1. Poetry + Docker(multi-stage) + docker-compose + Makefile によるローカル開発環境
2. `src/repository/hackernews_repository.py`: Hacker News (Algolia API) からのキーワード検索
3. `src/repository/bluesky_repository.py`: Bluesky (アプリパスワード認証) からのキーワード検索
4. `src/repository/seen_post_repository.py`: `footprints/sumobiji/seen/<source>.json` を使った重複除外
5. `src/repository/raw_archive_repository.py`: `footprints/sumobiji/raw/<source>/<date>.jsonl` への生データ保存
6. `src/repository/idea_archive_repository.py`: `footprints/sumobiji/ideas/<date>.json|.md` への分析結果保存
7. `src/service/collector_service.py`: 複数repositoryからの収集集約+重複除外の呼び出し
8. `src/service/analyzer_service.py`: Gemini API(無料枠)での分析・アイデア生成
9. `src/service/notify_service.py`: Discord向け通知メッセージの組み立て
10. `src/notifier/discord_notifier.py`: Discord Webhook送信
11. `src/controller/daily_controller.py`: 上記を束ねるフェーズ制御
12. `src/main.py`: DI配線・エントリポイント
13. `.github/workflows/daily.yml`: GitHub Actions cron(footprints checkoutとcommit & push含む)
14. `src/tests/`: service層・repository層のユニットテスト

## 受け入れ条件

- `make build && make run` でローカルのコンテナ経由で実行でき、Discordに通知が届く
- ローカル実行時、`~/projects/footprints/sumobiji/`配下に`seen/`・`raw/`・`ideas/`が作られ、2回連続実行した場合に2回目は新規投稿がなければ重複して通知されない
- `pytest`(`make test`)が全てパスする
- GitHub ActionsのSecrets設定後、`workflow_dispatch`で手動実行してDiscord通知とfootprintsへのコミットが確認できる

## 制約事項

- 今回はHacker NewsとBlueskyのみ実装する(Threads/X/Instagramは将来の拡張として実装しない)
- 外部APIの無料枠を超えない範囲で動作すること
- footprints認証情報(`FOOTPRINTS_TOKEN`等)は`.env`とGitHub Secretsのみで管理し、コードやドキュメントに実際の値を書かない
