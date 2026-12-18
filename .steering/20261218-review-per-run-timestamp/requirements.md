# requirements.md (Stage2レビューの日時キー化)

## 背景

Issue #8。`ideas/<date>.json`・`reviewed/<date>.json`が日付のみをキーにしているため、同じ日にパイプラインが複数回実行されると、2回目以降に生成された新しいドラフトアイデアが「その日は既にレビュー済み」として永久にレビューされなくなる。また`idea_archive_repository.save()`は同名ファイルを上書きするため、1回目の記録も消える。1日に複数回実行する運用もあり得るため、ファイルキーを日付(date)から実行時刻を含む日時(datetime)に変更する。

## 変更・追加する機能

1. `footprints/sumobiji/ideas/<date>.json|.md` → `ideas/<run_at>.json|.md`、`reviewed/<date>.json` → `reviewed/<run_at>.json`に変更する(`run_at`はファイルシステムで安全な日時形式)
2. `daily_controller.run()`の冒頭で実行時刻`run_at`を1つ生成し、ドラフト保存・レビュー保存の両方で同じ値を使う(1回の実行の成果物を紐付けられるようにする)
3. `_review_ideas()`の「`reviewed/<date>.json`が存在すればスキップ」ロジックを削除する。日時キー化により同一ファイルへの衝突自体が起きなくなるため、このガードは不要になる
4. Discordへの通知ヘッダー(ドラフト・レビューとも)に実行時刻(時分まで)を表示し、同日複数回実行時にどの実行の結果か見分けられるようにする
5. Stage3(`keyword_analysis_service` / `keyword_score_repository`)の日付キー管理・ファイル命名は対象外とする。累積データの日付重複問題は`.steering/20261217-keyword-precision-analysis`で指摘済みの既知課題として切り離す

## 受け入れ条件

- 同じ日に`main.py`(daily_controller経由)を複数回実行した場合、2回目以降に生成された新しいドラフトアイデアもレビューされ、`DISCORD_REVIEW_WEBHOOK_URL`に通知される
- `footprints/sumobiji/ideas/`・`reviewed/`配下のファイル名が実行時刻を含む形式になっている
- 同一実行内のドラフトファイルとレビューファイルが、同じ`run_at`値で紐付けられる
- 既存の日付のみのファイル(`2026-12-17.json`等)との後方互換・移行処理は行わない(footprintsは個人のアーカイブであり、過去データはそのまま残す)
- Stage3の集計ロジック・ファイル命名(`keyword_analysis/<date>.json`・`keyword_scores.json`)は変更しない

## 制約事項

- ファイル名に使う日時はファイルシステムで安全な形式にする(コロン`:`は使わない。例: `2026-12-18T05-49-07`)
- `footprints`配下のデータを本リポジトリにコミットしない方針は維持する
- `seen_post_repository`による投稿の重複除外ロジックは変更しない(これにより2回目以降の実行では新規投稿のみが対象になり、レビュー対象も自然に新規アイデアのみになる)
