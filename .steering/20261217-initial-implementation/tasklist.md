# tasklist.md (初回実装のタスクリスト)

## 開発環境

- [x] `src/pyproject.toml` / Poetry初期化(`requests`, `google-genai`を依存に追加、dev依存に`pytest`, `pytest-mock`, `pytest-cov`, `ruff`, `mypy`)
- [x] `infra/docker/python/Dockerfile`(multi-stage)作成
- [x] `docker-compose.yml`作成
- [x] `Makefile`作成(`up`, `down`, `build`, `exec`, `logs`, `run`, `test`, `lint`)
- [x] `.env.template`作成
- [x] `.devcontainer/devcontainer.json`作成(VSCode用)
- [x] `.gitignore`に`src/.venv/`, `**/__pycache__/`, `.env`を追記(既存分とマージ)

## モデル・設定

- [x] `src/model/post.py`: `CollectedPost`データクラス
- [x] `src/model/idea.py`: `BusinessIdea`データクラス
- [x] `src/config/settings.py`: 環境変数ローダー
- [x] `src/config/keywords.py`: HN/Bluesky用キーワードリスト

## Repository層

- [x] `src/repository/hackernews_repository.py`
- [x] `src/repository/bluesky_repository.py`
- [x] `src/repository/seen_post_repository.py`
- [x] `src/repository/raw_archive_repository.py`
- [x] `src/repository/idea_archive_repository.py`

## Service層

- [x] `src/service/collector_service.py`
- [x] `src/service/analyzer_service.py`(Gemini連携)
- [x] `src/service/notify_service.py`

## Notifier / Controller / main

- [x] `src/notifier/discord_notifier.py`
- [x] `src/controller/daily_controller.py`
- [x] `src/main.py`

## テスト

- [x] `src/tests/service/test_collector_service.py`
- [x] `src/tests/service/test_analyzer_service.py`(Geminiはモック)
- [x] `src/tests/service/test_notify_service.py`
- [x] `src/tests/repository/test_seen_post_repository.py`(`tmp_path`使用)

## CI / 運用

- [x] `.github/workflows/daily.yml`作成
- [x] README.md作成(セットアップ手順: Bluesky無料アカウント・アプリパスワード発行、Discord Webhook URL取得、Gemini APIキー取得、footprints用PAT発行、GitHub Secrets登録一覧)

## 検証

- [x] `make test`で全テストがパスすることを確認(17 passed)
- [x] `make lint`(ruff + mypy)がパスすることを確認
- [x] `make build && make run`でローカルコンテナ実行し、実際にHacker News APIから投稿を取得・footprintsへアーカイブできることを確認
- [x] Bluesky認証失敗・Gemini APIキー不正・Discord Webhook不正のいずれでも、例外を握りつぶして他の処理を継続することを確認(部分的失敗への耐性)
- [ ] `make build && make run`で実際にDiscordへ通知が届くことを確認 (理由: ダミーのGemini APIキー/Discord Webhook URLでは本物の通知まで到達できないため、実際のシークレットを設定後に要確認)
- [ ] 2回連続実行し、2回目は重複して通知されないことを確認 (理由: 上記と同様、実際のGemini成功パスに到達しないと既読マークが行われないため、実シークレット設定後に要確認。ロジック自体は`test_collector_service.py`のパラメータ化テストで検証済み)
- [ ] GitHub SecretsをUIで登録後、`workflow_dispatch`で手動実行しActionsログとDiscord通知・footprintsへのコミットを確認 (理由: 実際のGitHub Secrets登録はユーザー側の作業)
