# tasklist.md (キーワードチューニングルーティンの確立)

## 実装タスク

- [ ] 1. `Makefile`の`keyword`ターゲットを削除
- [ ] 2. `src/tools/tune_keywords.py`とその対応テスト(存在すれば)を削除
- [ ] 3. `model/keyword_tuning_result.py`を作成(`action_required` / `summary` / `remove_candidates` / `watch` / `keep`)
- [ ] 4. `src/service/keyword_tuning_service.py`を作成
  - `keyword_scores.json`の読み込み
  - `config/keywords.py`の現行一覧も取得し、0ヒットキーワードも認識できるようにする
  - Geminiへのプロンプト組み立て・呼び出し・JSONパース(失敗時は`action_required=false`でフェイルセーフ、`review_service.py`と同じパターン)
- [ ] 5. `src/repository/github_issue_repository.py`を作成(`GITHUB_TOKEN`でGitHub REST APIにIssue作成リクエスト)
- [ ] 6. `src/controller/keyword_tuning_controller.py`を作成(集計→Gemini提案→Issue作成→Discord通知のフェーズ制御)
- [ ] 7. `src/main_keyword_tuning.py`を作成(DI配線・起動)
- [ ] 8. `service/notify_service.py`に週次キーワード評価用の通知メッセージ組み立てメソッドを追加(「週次キーワード評価」見出し、Issue作成時はURL+要約を含める)
- [ ] 9. GitHubリポジトリに`keyword-tuning`ラベルを作成
- [ ] 10. `.github/workflows/keyword-tuning.yml`を作成(週次cron + `workflow_dispatch`、`permissions: issues: write`)
- [ ] 11. `docs/functional-design.md`に週次ワークフロー節とMermaid図(シーケンス図)を追加
- [ ] 12. `README.md`の`make keyword`節を削除し、週次自動チューニングの説明に差し替え
- [ ] 13. `src/tests/service/test_keyword_tuning_service.py`等、JSONパース成功/失敗ケースのユニットテストを追加
- [ ] 14. `make lint` / 型チェック(`ruff` / `mypy`)を実施
- [ ] 15. `workflow_dispatch`でGitHub Actions上から手動実行し、Discord通知(およびテストデータでのIssue作成)が期待通り動くことを確認

## 完了条件

- `make keyword`関連のファイル・記述がリポジトリから消えている
- 週次ワークフローが`workflow_dispatch`から正常終了し、Discordに通知が届く
- テストデータ上で`action_required=true`相当のケースを再現し、Issueが`keyword-tuning`ラベル付きでテンプレート通りに作成されることを確認する
- `ruff` / `mypy` / `pytest`がすべて通る
