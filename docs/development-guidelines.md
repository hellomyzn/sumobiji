# development-guidelines.md (開発ガイドライン)

## コーディング規約

- `ruff format` / `ruff check` を必ず実行してからコミットする
- `mypy` による型チェックをパスすること(すべての関数に型ヒントを付与する)
- パブリック関数・クラスにはdocstringを付与する(WHYが非自明な場合のみ詳細に書き、自明なWHATは書かない)

## 命名規則

| 対象 | 規則 | 例 |
|---|---|---|
| Repositoryクラス | `XxxRepository` | `HackernewsRepository`, `SeenPostRepository` |
| Serviceクラス | `XxxService` | `CollectorService`, `AnalyzerService`, `NotifyService` |
| Controllerクラス | `XxxController` | `DailyController` |
| データクラス(model) | 名詞 | `CollectedPost`, `BusinessIdea` |
| モジュール/ファイル | `snake_case` | `hackernews_repository.py` |
| クラス | `PascalCase` | `CollectorService` |
| 関数・変数 | `snake_case` | `fetch_posts()` |

## 依存方向

```
controller → service → repository
                ↓
            notifier
```

- 逆依存禁止
- `notifier`は`service`からのみ利用し、`repository`と交差しない
- `repository`は`typing.Protocol`でインターフェースを定義し、`service`はそのProtocol型に依存する(実装クラスに直接依存しない)。これによりテスト時にモックへ差し替えられる

## スタイリング規約

- `ruff`のデフォルトルールセットに従う(行長・import順など)
- 外部依存ライブラリは必要最小限に留める(標準ライブラリで実現できる場合は追加しない)

## テスト規約(TDD)

**実装前にテストを書く。** Red → Green → Refactor のサイクルで進める。

### ファイル配置

テストは`src/tests/`配下に、`src/`と対応するディレクトリ構造で配置する。

```
src/service/collector_service.py       →  src/tests/service/test_collector_service.py
src/repository/seen_post_repository.py →  src/tests/repository/test_seen_post_repository.py
```

### モックの作り方

`repository`のProtocolに対するモックを用意し、`service`のテストでは実際のHTTP通信・ファイルI/Oを行わない。

```python
class FakeSeenPostRepository:
    def __init__(self) -> None:
        self._seen: dict[str, str] = {}

    def has(self, post_id: str) -> bool:
        return post_id in self._seen

    def mark_seen(self, post_id: str, date: str) -> None:
        self._seen[post_id] = date
```

### パラメータ化テスト

複数ケースは`pytest.mark.parametrize`でまとめる(Go のテーブル駆動テストに相当)。

```python
import pytest

@pytest.mark.parametrize(
    ("seen_ids", "expected_new_count"),
    [
        ({}, 2),
        ({"p1": "2026-12-16", "p2": "2026-12-16"}, 0),
        ({"p1": "2026-12-16"}, 1),
    ],
)
def test_filter_new_posts(seen_ids, expected_new_count):
    ...
```

### テスト対象の優先順位

| レイヤー | テスト方針 |
|---|---|
| `service` | フェイクRepositoryを使ったユニットテストを優先 |
| `repository` | 純粋なパース・整形ロジックは必ずテストを書く。ファイルI/Oは`tmp_path`フィクスチャを使う |
| `controller` | フェイクserviceを使ってフェーズ制御をテスト |
| `notifier` | `requests_mock`やモックサーバでHTTP送信をテスト |

### 実行

```bash
make test          # pytest実行
make test-cov       # カバレッジ付き
```

`make test`がパスすることを確認してからコミットする。

## Git規約

- 小さな粒度でコミットを作る
- 設計変更は`docs/`を先に更新してからコードを変更する
- コミットメッセージ: `<type>: <summary>`(例: `fix: prevent duplicate notification`, `add: bluesky repository`, `update: keyword list`)
- 秘匿情報(Webhook URL・APIキー・footprints認証トークン)は絶対にコミットしない

## セキュリティ

- APIキー・Webhook URL・PATのハードコード禁止。必ず環境変数(`.env`またはGitHub Secrets)経由で渡す
- 外部API(Hacker News, Bluesky, Gemini, Discord)のレスポンスは適切にバリデーションしてから利用する(想定外のフィールド欠落に対して例外を発生させず、ログに記録してスキップする)
- 依存ライブラリ追加時は既知の脆弱性がないか確認する

## footprints運用

- 収集データ・既読ID・アイデア履歴は本リポジトリに一切コミットしない。すべて別リポジトリ`footprints`の`sumobiji/`配下で管理する
- `footprints`への書き込み認証情報(`FOOTPRINTS_TOKEN`)はこのリポジトリのGitHub Secretsにのみ保存する
- `footprints/sumobiji/`のスキーマ変更時は、`docs/functional-design.md`のデータモデル定義も同時に更新する
- `seen/<source>.json`が肥大化した場合は、読み込み時に古いレコード(30日超)を削除するローテーション運用とする(実装済みの前提)
