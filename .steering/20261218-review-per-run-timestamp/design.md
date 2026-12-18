# design.md (Stage2レビューの日時キー化)

## 実装アプローチ

`daily_controller.run()`の冒頭で`run_at = datetime.now()`を1つ生成し、ドラフト保存・レビュー保存の両方に同じ値を渡す。Stage3(キーワード評価)は従来通り`date.today()`を使い続け、今回の変更の対象外とする。

## 変更するコンポーネント

| ファイル | 変更内容 |
|---|---|
| `src/controller/daily_controller.py` | `run()`冒頭で`run_at = datetime.now()`を生成。`idea_archive_repository.save(ideas, run_at)` / `notify_service.build_discord_messages(ideas, run_at, ...)` / `_review_ideas(ideas, posts, run_at)` に渡す。`_review_ideas()`内の`review_archive_repository.exists(...)`チェックを削除し、常にレビューを実行する |
| `src/repository/idea_archive_repository.py` | `save(self, ideas, run_at: datetime \| None = None)`に変更。ファイル名を`{run_at:%Y-%m-%dT%H-%M-%S}.json` / `.md`に変更。Markdown見出しにも日時を表示 |
| `src/repository/review_archive_repository.py` | `exists()`メソッドを削除。`save(self, reviews, run_at: datetime \| None = None)`に変更。ファイル名を`{run_at:%Y-%m-%dT%H-%M-%S}.json`に変更。ペイロードの`"date"`/`"reviewed_at"`フィールドは`run_at`のISO文字列(秒まで)に変更 |
| `src/service/notify_service.py` | `build_discord_messages(ideas, run_at: datetime, source_counts)` / `build_review_messages(reviews, run_at: datetime)`に変更。見出しに日時(`%Y-%m-%d %H:%M`)を表示し、同日複数回実行時に見分けられるようにする |
| `src/tests/repository/test_review_archive_repository.py` | `exists()`関連テストを削除し、`save()`が`datetime`ベースのファイル名で保存されることを確認するテストに変更 |
| `src/tests/service/test_notify_service.py` | `build_discord_messages` / `build_review_messages`のテスト引数を`date`から`datetime`に変更 |
| `docs/functional-design.md` | データモデル節(アイデア履歴アーカイブ・アイデア精査結果)のファイル名表記を`<date>.json`→`<datetime>.json`に更新 |
| `docs/repository-structure.md` | footprints側構成のツリー表記を更新 |

## 変更しないもの

- `src/service/keyword_analysis_service.py` / `src/repository/keyword_score_repository.py`: `date`ベースのまま(Stage3は対象外)
- `src/repository/seen_post_repository.py`: 投稿の重複除外ロジックは変更しない
- `src/main_keyword_tuning.py` / 週次ワークフロー: 無関係のため変更しない

## ファイル名フォーマット

`YYYY-MM-DDTHH-MM-SS`(コロンの代わりにハイフン。例: `2026-12-18T05-49-07.json`)。`strftime("%Y-%m-%dT%H-%M-%S")`で生成する。日時生成・フォーマットのロジックは2ファイル(`idea_archive_repository.py` / `review_archive_repository.py`)それぞれに直接書く(共通化するほどの複雑さではないため)。

## 影響範囲

- footprintsの既存データ(`ideas/2026-12-17.json`等、日付のみのファイル)はそのまま残り、今後は新しいファイル名形式で追記される。移行・リネームは行わない
- `.claude/commands/review-ideas.md`(`/review-ideas`、ローカルClaude Code手動フォールバック)は、`ideas/*.json`と`reviewed/*.json`の**ファイル名(stem)の集合差分**で未精査分を特定する仕組みであり、stemが日付か日時かに依存しないため、比較ロジック自体は変更不要。ただし説明文中の「日付」という表現・`<date>`というプレースホルダ名を、実態に合わせて「ファイル名(実行時刻)」に類する表現に更新する
