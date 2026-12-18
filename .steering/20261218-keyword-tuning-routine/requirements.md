# requirements.md (キーワードチューニングルーティンの確立)

## 背景

Issue #6。`make keyword`(ローカルDocker起動+ホスト側`claude -p`)は手順が重く、実行頻度・価値のバランスが悪い。キーワードごとの評価データ(`noise_rate`・`idea_link_score`)は既存のStage3(日次自動・Gemini)がすでに`footprints/sumobiji/keyword_analysis/keyword_scores.json`に累積しており、これは変更不要。必要なのは「週1回、蓄積データを見てキーワードの追加・変更・削除を提案し、対応が必要なら人間に知らせる」というチューニングルーティンを**GitHub Actionsで自動化**することのみ。

## 変更・追加する機能

1. **`make keyword`の廃止**: `Makefile`の`keyword`ターゲット、ローカルDocker経由の`tune_keywords.py`実行、ホスト側`claude -p`呼び出しを削除する
2. **週次GitHub Actionsワークフローの新設**: 週1回(cron)、`keyword_scores.json`を読み込み、Gemini APIでキーワードの追加/変更/削除を提案し、「対応要否」を判定する
3. **Discord通知**: 週次ワークフローの結果(対応要否・提案内容)を、既存の`DISCORD_KEYWORD_WEBHOOK_URL`(日次Stage3と同じチャンネル)に毎回通知する。見出し等で「週次キーワード評価」であることが日次の通知と区別できるようにする。Issueを作成した場合は、通知内にそのURLと要約を含める
4. **GitHub Issueの条件付き自動作成**: 「対応が必要」と判定された場合のみ、既定のテンプレートに沿ってGitHub Issueを自動作成する(ラベル`keyword-tuning`)。対応不要の週はIssueを作らずDiscord通知のみ
5. **Issue本文テンプレートの確定**(確定済み、下記参照)
6. **ドキュメント更新**: `docs/functional-design.md`に週次ワークフローのMermaid図を追加。`README.md`から`make keyword`の説明を削除

## 確定したIssue本文テンプレート

```markdown
## 概要
<対応要否と主な理由を1〜2文で>

## REMOVE候補

| キーワード | 累計ヒット数 | 平均ノイズ率 | 平均アイデア紐付きスコア | 提案 | 理由 |
|---|---|---|---|---|---|
| {{keyword}} | {{hit_count}} | {{noise_rate}}% | {{idea_link_score}} | 削除 / 言い換え→"..." / 分割 / 現状維持 | {{reason}} |

## 様子見(データ不足・ボーダーライン)
- {{keyword}}: {{reason}}

## 良好(変更不要)
- {{keyword}}({{noise_rate}}%)

## 参考データ
- 集計元: `footprints/sumobiji/keyword_analysis/keyword_scores.json`
- 対象期間: {{start_date}} 〜 {{end_date}}(直近7日)

---
*このIssueは週次GitHub Actionsワークフロー(`.github/workflows/keyword-tuning.yml`)により自動生成されました。対応する場合は`.steering/`でrequirements→design→tasklistの承認を経てから`config/keywords.py`を編集してください。*
```

## 受け入れ条件

- `Makefile`に`keyword`ターゲットが存在しない
- 週次ワークフローが毎週1回自動実行され、`keyword_scores.json`の内容に基づいてGeminiが提案を生成する
- 実行のたびにDiscordへ結果が通知される(対応要否に関わらず)。通知には「週次キーワード評価」であることが明記され、日次のStage3通知と見分けがつく
- 「対応が必要」と判定された場合のみ、上記テンプレートに沿ったGitHub Issueが`keyword-tuning`ラベル付きで自動作成される
- Issueを作成した場合、Discord通知にそのIssueのURLと要約(概要・REMOVE候補数など)が含まれる
- 「対応不要」の場合はIssueが作成されない
- Gemini呼び出しの追加(週1回)が既存の無料枠を圧迫しない
- `docs/functional-design.md`に週次ワークフローのMermaid図が追加されている
- `README.md`から`make keyword`節が削除されている
- `config/keywords.py`の自動編集は行わない(Issueを見た人間が`.steering`フローを経て編集する)

## 制約事項

- 新しいワークフローはGitHub Actionsの`GITHUB_TOKEN`(`issues: write`権限)でIssueを作成する。新規Secretは追加しない
- Geminiへのプロンプトは`keyword_scores.json`の内容を埋め込む形とし、リポジトリの自発的な探索は行わない(Claude Codeのエージェント的探索とは異なる)
- footprintsへの読み書きは既存の`FOOTPRINTS_DIR`/checkoutパターンを踏襲する
- Discord通知先Webhookは既存の`DISCORD_KEYWORD_WEBHOOK_URL`を流用する(新設しない)
