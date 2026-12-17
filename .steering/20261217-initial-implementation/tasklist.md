# tasklist.md (初回実装のタスクリスト)

## 開発環境

- [ ] `src/pyproject.toml` / Poetry初期化(`requests`, `google-genai`を依存に追加、dev依存に`pytest`, `pytest-mock`, `pytest-cov`, `ruff`, `mypy`)
- [ ] `infra/docker/python/Dockerfile`(multi-stage)作成
- [ ] `docker-compose.yml`作成
- [ ] `Makefile`作成(`up`, `down`, `build`, `exec`, `logs`, `run`, `test`, `lint`)
- [ ] `.env.template`作成
- [ ] `.devcontainer/devcontainer.json`作成(VSCode用)
- [ ] `.gitignore`に`src/.venv/`, `**/__pycache__/`, `.env`を追記(既存分とマージ)

## モデル・設定

- [ ] `src/model/post.py`: `CollectedPost`データクラス
- [ ] `src/model/idea.py`: `BusinessIdea`データクラス
- [ ] `src/config/settings.py`: 環境変数ローダー
- [ ] `src/config/keywords.py`: HN/Bluesky用キーワードリスト

## Repository層

- [ ] `src/repository/hackernews_repository.py`
- [ ] `src/repository/bluesky_repository.py`
- [ ] `src/repository/seen_post_repository.py`
- [ ] `src/repository/raw_archive_repository.py`
- [ ] `src/repository/idea_archive_repository.py`

## Service層

- [ ] `src/service/collector_service.py`
- [ ] `src/service/analyzer_service.py`(Gemini連携)
- [ ] `src/service/notify_service.py`

## Notifier / Controller / main

- [ ] `src/notifier/discord_notifier.py`
- [ ] `src/controller/daily_controller.py`
- [ ] `src/main.py`

## テスト

- [ ] `src/tests/service/test_collector_service.py`
- [ ] `src/tests/service/test_analyzer_service.py`(Geminiはモック)
- [ ] `src/tests/service/test_notify_service.py`
- [ ] `src/tests/repository/test_seen_post_repository.py`(`tmp_path`使用)

## CI / 運用

- [ ] `.github/workflows/daily.yml`作成
- [ ] README.md作成(セットアップ手順: Bluesky無料アカウント・アプリパスワード発行、Discord Webhook URL取得、Gemini APIキー取得、footprints用PAT発行、GitHub Secrets登録一覧)

## 検証

- [ ] `make build && make run`でローカル実行し、Discord通知を確認
- [ ] 2回連続実行し、2回目は重複通知されないことを確認
- [ ] `make test`で全テストがパスすることを確認
- [ ] GitHub SecretsをUIで登録後、`workflow_dispatch`で手動実行しActionsログとDiscord通知・footprintsへのコミットを確認
