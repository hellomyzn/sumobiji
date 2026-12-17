# design.md (初回実装の設計)

## 実装アプローチ

`docs/`で定義したController/Service/Repository構成を、Poetry + Docker(multi-stage)の開発環境上に実装する。`~/projects/ikigai`(Dockerfile/docker-compose/Makefile)と`~/projects/go/yt-notifier`(footprints連携・GitHub Actions)の既存実装パターンを踏襲する。

## 環境変数設計 (`.env.template`)

```
PROJECT_NAME=sumobiji

# コンテナ内の基本設定
TZ=Asia/Tokyo
USER_NAME=<USER_NAME>
GROUP_NAME=<GROUP_NAME>
UID=1000
GID=1000
WORKDIR=/home/${USER_NAME}/workspace

# footprints連携(ローカル開発用。実パスに書き換える)
FOOTPRINTS_DIR=/your/local/path/to/footprints/sumobiji

# アプリケーションシークレット
DISCORD_WEBHOOK_URL=
GEMINI_API_KEY=
BLUESKY_HANDLE=
BLUESKY_APP_PASSWORD=
```

GitHub Actions側では、`FOOTPRINTS_DIR`は`footprints/sumobiji`(checkoutしたfootprintsリポジトリ内の相対パス)を指す。それ以外のシークレットはGitHub Secretsからそのまま注入する。

## Dockerfile (`infra/docker/python/Dockerfile`)

`ikigai`と同じmulti-stage構成。

```dockerfile
# 1. builder stage
FROM python:3.11-slim-bookworm AS builder
WORKDIR /app
RUN pip install --upgrade pip && pip install poetry --no-cache-dir
RUN poetry config virtualenvs.create false
COPY src/pyproject.toml src/poetry.lock ./
RUN poetry install --no-root

# 2. final stage
FROM python:3.11-slim-bookworm AS dev
ARG USER_NAME
ARG GROUP_NAME
ARG UID
ARG GID
ARG WORKDIR
RUN mkdir -p ${WORKDIR}
WORKDIR ${WORKDIR}
RUN groupadd -g ${GID} ${GROUP_NAME} && \
    useradd -lm -s /bin/bash -u ${UID} -g ${GID} ${USER_NAME}
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
USER ${USER_NAME}
CMD ["bash"]
```

## docker-compose.yml

```yaml
services:
  workspace:
    container_name: ${PROJECT_NAME:-sumobiji}
    build:
      context: .
      dockerfile: ./infra/docker/python/Dockerfile
      args:
        USER_NAME: ${USER_NAME}
        GROUP_NAME: ${GROUP_NAME}
        UID: ${UID}
        GID: ${GID}
        WORKDIR: ${WORKDIR}
    working_dir: ${WORKDIR}
    tty: true
    env_file:
      - .env
    volumes:
      - type: bind
        source: ./src
        target: ${WORKDIR}
      - type: bind
        source: ${FOOTPRINTS_DIR}
        target: ${WORKDIR}/footprints
    environment:
      - TZ=${TZ}
      - FOOTPRINTS_DIR=${WORKDIR}/footprints
```

## Makefile

```makefile
up:
	docker compose up -d --build
down:
	docker compose down
build:
	docker compose build --no-cache --force-rm
exec:
	docker compose exec workspace bash
logs:
	docker compose logs -f
run:
	@make up
	@sleep 2
	docker compose exec workspace bash -c "python main.py"
	@make down
test:
	@make up
	@sleep 2
	docker compose exec workspace bash -c "pytest"
	@make down
lint:
	@make up
	@sleep 2
	docker compose exec workspace bash -c "ruff check . && mypy ."
	@make down
```

## モジュール設計

### `model/post.py`

```python
@dataclass
class CollectedPost:
    id: str
    source: str
    text: str
    url: str
    created_at: str  # ISO8601
    raw: dict  # ソース固有の生データ(raw_archive_repository用)
```

### `model/idea.py`

```python
@dataclass
class BusinessIdea:
    pain_point: str
    idea: str
    validation_step: str
    source_urls: list[str]
```

### `repository/hackernews_repository.py` / `bluesky_repository.py`

- 共通Protocol: `class SourceRepository(Protocol): def fetch(self) -> list[CollectedPost]: ...`
- `HackernewsRepository.fetch()`: `config/keywords.py`の`HACKERNEWS_KEYWORDS`を1件ずつ`https://hn.algolia.com/api/v1/search_by_date`に投げ、`CollectedPost`に変換。`raw`には取得した生JSONをそのまま格納
- `BlueskyRepository.fetch()`: `com.atproto.server.createSession`でトークン取得 → `config/keywords.py`の`BLUESKY_KEYWORDS`を1件ずつ`app.bsky.feed.searchPosts`に投げ、`CollectedPost`に変換。失敗時(認証エラー等)は例外をログに記録し空リストを返す(呼び出し元を落とさない)

### `repository/seen_post_repository.py`

- `has(source: str, post_id: str) -> bool`
- `mark_seen(source: str, post_id: str, date: str) -> None`
- `prune_old(days: int = 30) -> None`
- 内部的に`footprints/seen/<source>.json`を読み書き

### `repository/raw_archive_repository.py`

- `append(post: CollectedPost) -> None`: `footprints/raw/<source>/<today>.jsonl`に1行追記

### `repository/idea_archive_repository.py`

- `save(ideas: list[BusinessIdea], date: str) -> None`: `footprints/ideas/<date>.json`と`.md`の両方を書き出す

### `service/collector_service.py`

- `collect_new_posts(repositories: list[SourceRepository]) -> list[CollectedPost]`
  1. 各repositoryの`fetch()`を呼び出し結果を集約(1つが例外でも他は継続)
  2. `id`で重複排除
  3. `seen_post_repository.has()`で既読を除外した「新規投稿」のみ返す
  4. 返す前に`raw_archive_repository.append()`で全件(新規分)をアーカイブ

### `service/analyzer_service.py`

- `analyze(posts: list[CollectedPost]) -> list[BusinessIdea]`
- `google-genai`でGeminiにプロンプトを送信。入力は新規投稿のソース名・テキスト・URLのリスト
- プロンプト概要: 「以下はSNS/フォーラムの投稿です。これらから読み取れる生活者・事業者の課題を抽出し、小さく始められるスモールビジネスアイデアを2〜3個、日本語でJSON配列として出力してください。各要素は pain_point, idea, validation_step, source_urls を持つこと」
- レスポンスをJSONとしてパースし`BusinessIdea`のリストに変換。パース失敗時は空リストを返しログに記録

### `service/notify_service.py`

- `build_discord_payload(ideas: list[BusinessIdea], date: str, source_counts: dict[str, int]) -> dict`
- Discord embed形式のペイロードを組み立てる(タイトル: `📈 今日のスモールビジネスアイデア (<date>)`、フィールドごとにアイデア、フッターにソース別件数)

### `notifier/discord_notifier.py`

- `send(webhook_url: str, payload: dict) -> None`: `requests.post`でWebhook送信。失敗時はログに記録(例外を再送出しない)

### `controller/daily_controller.py`

```python
def run(self) -> None:
    posts = self.collector_service.collect_new_posts(self.repositories)
    if not posts:
        return
    ideas = self.analyzer_service.analyze(posts)
    if not ideas:
        return
    self.idea_archive_repository.save(ideas, today)
    payload = self.notify_service.build_discord_payload(ideas, today, source_counts)
    self.discord_notifier.send(webhook_url, payload)
    for post in posts:
        self.seen_post_repository.mark_seen(post.source, post.id, today)
    self.seen_post_repository.prune_old()
```

### `main.py`

- 環境変数から各種設定を読み込み、上記クラスを生成してDI配線し`DailyController.run()`を呼ぶだけ

## GitHub Actions (`.github/workflows/daily.yml`)

`yt-notifier`の`notify.yml`と同じ構成。

```yaml
name: Daily business idea digest

on:
  schedule:
    - cron: '0 0 * * *'  # 09:00 JST
  workflow_dispatch:

concurrency:
  group: sumobiji
  cancel-in-progress: false

jobs:
  run:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Check out footprints repository
        uses: actions/checkout@v4
        with:
          repository: hellomyzn/footprints
          path: footprints
          token: ${{ secrets.FOOTPRINTS_TOKEN }}
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install poetry && cd src && poetry install --no-root
      - name: Run daily job
        working-directory: src
        env:
          DISCORD_WEBHOOK_URL: ${{ secrets.DISCORD_WEBHOOK_URL }}
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
          BLUESKY_HANDLE: ${{ secrets.BLUESKY_HANDLE }}
          BLUESKY_APP_PASSWORD: ${{ secrets.BLUESKY_APP_PASSWORD }}
          FOOTPRINTS_DIR: ${{ github.workspace }}/footprints/sumobiji
        run: poetry run python main.py
      - name: Commit footprints updates
        working-directory: footprints
        env:
          GIT_AUTHOR_NAME: ${{ secrets.FOOTPRINTS_AUTHOR_NAME }}
          GIT_AUTHOR_EMAIL: ${{ secrets.FOOTPRINTS_AUTHOR_EMAIL }}
          GIT_COMMITTER_NAME: ${{ secrets.FOOTPRINTS_AUTHOR_NAME }}
          GIT_COMMITTER_EMAIL: ${{ secrets.FOOTPRINTS_AUTHOR_EMAIL }}
        run: |
          if ! git diff --quiet; then
            git add sumobiji
            git commit -m "update: sumobiji daily digest"
            git push
          fi
```

必要なGitHub Secrets: `DISCORD_WEBHOOK_URL`, `GEMINI_API_KEY`, `BLUESKY_HANDLE`, `BLUESKY_APP_PASSWORD`, `FOOTPRINTS_TOKEN`, `FOOTPRINTS_AUTHOR_NAME`, `FOOTPRINTS_AUTHOR_EMAIL`

## 影響範囲の分析

- 新規リポジトリのため既存コードへの影響なし
- `footprints`リポジトリに`sumobiji/`ディレクトリが新設される(他ドメインフォルダには影響しない)
