# tasklist.md (Stage2レビューの日時キー化)

## 実装タスク

- [ ] 1. `src/controller/daily_controller.py`: `run()`冒頭で`run_at = datetime.now()`を生成し、`idea_archive_repository.save(ideas, run_at)` / `notify_service.build_discord_messages(ideas, run_at, ...)` / `_review_ideas(ideas, posts, run_at)` に渡すよう変更。`_review_ideas()`内の`review_archive_repository.exists(...)`によるスキップ分岐を削除し、常に`review_service.review()`を実行する
- [ ] 2. `src/repository/idea_archive_repository.py`: `save(self, ideas, run_at: datetime | None = None)`に変更。ファイル名を`{run_at:%Y-%m-%dT%H-%M-%S}.json` / `.md`に変更。Markdown見出しにも日時を表示
- [ ] 3. `src/repository/review_archive_repository.py`: `exists()`メソッドを削除。`save(self, reviews, run_at: datetime | None = None)`に変更。ファイル名を`{run_at:%Y-%m-%dT%H-%M-%S}.json`に変更。ペイロードの`"date"`/`"reviewed_at"`を`run_at`のISO文字列に変更
- [ ] 4. `src/service/notify_service.py`: `build_discord_messages(ideas, run_at: datetime, source_counts)` / `build_review_messages(reviews, run_at: datetime)`に変更。見出しに`%Y-%m-%d %H:%M`形式で時刻を表示
- [ ] 5. `src/tests/repository/test_review_archive_repository.py`: `exists()`関連テストを削除し、`save()`が日時ベースのファイル名で保存されることを確認するテストに変更
- [ ] 6. `src/tests/repository/test_idea_archive_repository.py`を新規作成(これまでテストが無かったため)。`save()`のファイル名・Markdown出力を確認する
- [ ] 7. `src/tests/service/test_notify_service.py`: `build_discord_messages` / `build_review_messages`のテスト引数を`date`から`datetime`に変更し、見出しに時刻が含まれることを確認するアサーションを追加
- [ ] 8. `docs/functional-design.md`: データモデル節(アイデア履歴アーカイブ・アイデア精査結果)のファイル名表記を更新
- [ ] 9. `docs/repository-structure.md`: footprints側構成のツリー表記を更新
- [ ] 10. `.claude/commands/review-ideas.md`: 「日付」という表現・`<date>`プレースホルダを、実態(ファイル名=実行時刻)に合わせた表現に更新
- [ ] 11. `make lint` / 型チェック(`ruff` / `mypy`)、`make test`を実施
- [ ] 12. ローカルで`make run`を2回連続実行し、1回目・2回目それぞれで新しい`ideas/<run_at>.json`・`reviewed/<run_at>.json`が作られ、2回目のレビューがスキップされずに実行されることを確認する(新規投稿が無ければ2回目は早期終了するため、必要ならテスト用に`seen/`から一部IDを除く等で新規投稿がある状態を作る)

## 完了条件

- 同日に複数回パイプラインを実行しても、各実行のドラフトアイデアがそれぞれレビューされ、Discordに通知される
- `keyword_analysis_service`に渡される`reviews`が、スキップ分岐によって空になることがない(紐付きスコアが常に0になるバグが解消される)
- `ruff` / `mypy` / `pytest`がすべて通る
- `/review-ideas`の説明文が新しいファイル命名と整合している
