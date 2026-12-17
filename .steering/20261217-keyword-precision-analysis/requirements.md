# requirements.md (キーワードヒット精度分析)

関連: [Issue #4](https://github.com/hellomyzn/sumobiji/issues/4)

## 今回の作業の要求内容

`config/keywords.py`の各キーワードについて、実際にどれくらいノイズ(無関係なヒット)を拾っているかを分析し、キーワードリストの改善につなげたい。

## 全体フロー

```mermaid
graph TD
    subgraph "毎日自動(GitHub Actions)"
        A[収集: collector_service<br/>matched_keywords付き] --> B[ドラフトアイデア生成: analyzer_service<br/>Gemini呼び出し1回目]
        B --> C[footprints/ideas/date.json・.md]
        B --> D[DISCORD_WEBHOOK_URL に通知]
        B --> E["アイデア精査: review_service (Issue #5)<br/>Gemini呼び出し2回目"]
        E --> F[footprints/reviewed/date.json]
        E --> G[DISCORD_REVIEW_WEBHOOK_URL に通知]
        A --> H["キーワード評価: keyword_analysis_service (本Issue)<br/>Gemini呼び出し3回目(ノイズ率サンプル判定)"]
        F --> H
        H --> I[footprints/keyword_analysis/date.json・.md 日次]
        H --> J["footprints/keyword_analysis/keyword_scores.json 累積<br/>(hit_count, noise_rate, idea_link_score)"]
        H --> K[DISCORD_KEYWORD_WEBHOOK_URL に通知]
    end

    subgraph "手動(ローカル、API追加コストなし)"
        J --> L["make keyword ステップA: 集計<br/>tune_keywords.py (Docker/Python, LLM不要)"]
        L --> M[footprints/keyword_analysis/latest_report.md]
        M --> N["make keyword ステップB: 提案<br/>claude -p (ホスト側Claude Code)"]
        N --> O[ターミナルに改善提案を出力<br/>キーワード変更案 + 評価基準自体の見直し案]
        O --> P{ユーザーが承認?}
        P -- Yes --> Q[インタラクティブなClaude Codeセッションで<br/>config/keywords.py を編集・コミット]
        P -- No --> R[据え置き・様子見]
    end
```

- 上半分(自動): 毎日GitHub Actionsで完結し、Gemini APIを1日3回呼び出す(無料枠に対して十分余裕がある。詳細は後述)
- 下半分(手動): `make keyword`を実行したときだけ動く。集計はLLM不要の機械的処理、提案はホスト側の`claude -p`(追加API費用なし)。**`config/keywords.py`の実編集は必ず人間の承認後**、別のインタラクティブセッションで行う

## 変更・追加する内容

1. **(実施済み・前提)** `CollectedPost.matched_keywords`で、どの投稿がどのキーワードでヒットしたかを記録する(コミット済み: `src/model/post.py`, `src/repository/hackernews_repository.py`, `src/repository/bluesky_repository.py`, `src/service/collector_service.py`)
2. **([Issue #5](https://github.com/hellomyzn/sumobiji/issues/5)・前提として先に実装)** ドラフトアイデアをGeminiで自動精査(採点・判定)し、`footprints/sumobiji/reviewed/<date>.json`に保存・`DISCORD_REVIEW_WEBHOOK_URL`に通知する機能を毎日のパイプラインに追加する
3. `footprints/sumobiji/raw/<source>/<date>.jsonl`を読み、キーワードごとのヒット件数を集計する
4. 各キーワードについて、ヒットした投稿本文をGeminiでサンプル判定し、「意図通りのペインを拾えているか/ノイズか」を判定する
5. 各キーワードのヒット投稿が、2.の精査結果(`reviewed/<date>.json`)でどう評価されたか(pursue/maybe/drop・スコア)を紐付け、「アイデア紐付きスコア」として算出する
6. 上記を`footprints/sumobiji/keyword_analysis/keyword_scores.json`に**累積**記録し、将来的にグラフ等で可視化できる形にする
7. 日次レポートを日本語で`DISCORD_KEYWORD_WEBHOOK_URL`に通知し、ノイズが多い/アイデアに繋がっていないキーワードの改善案を提示する

## 受け入れ条件

- キーワードごとのヒット件数の一覧が得られる
- ノイズが多いと判断したキーワードについて、具体的な誤ヒット例を示せる
- キーワードごとの「アイデア紐付きスコア」が、Gemini自動精査(Issue #5)の判定結果と連動して算出される
- `keyword_scores.json`に日々の結果が累積され、過去分を上書きせず時系列で追える
- `config/keywords.py`の修正案(削除/修正/追加)をユーザーに提示し、承認を得てから反映する

## 制約事項

- 今回は`matched_keywords`が記録される前に収集されたデータ(過去の`raw/`ログ)には属性情報がないため、分析対象は`matched_keywords`導入後に新しく収集したデータとする
- キーワードリストの自動チューニング(機械的な削除)はせず、必ず人間(ユーザー)の承認を得てから`config/keywords.py`を変更する

## 実行方式の変更(ローカルClaude Code → Gemini API)

ユーザーの意向により、Stage2(`/review-ideas`)とは異なり、キーワード精度分析は**Gemini API**で行い、**毎日の自動実行(`main.py`の一部)**とする。結果はDiscordの専用Webhookに通知する。

### Gemini無料枠への影響(実現可能性の検討)

無料枠(Flash系): **5 RPM(1分あたり) / 20 RPD(1日あたり) / 250,000 TPM(1分あたりの入力トークン)**。

現状の1日あたりのGemini呼び出し回数:

| 呼び出し | 回数/日 | 備考 |
|---|---|---|
| ビジネスアイデア生成(`analyzer_service`、最大10個) | 1回 | 既存機能 |
| アイデア精査(新規、[Issue #5](https://github.com/hellomyzn/sumobiji/issues/5)) | 1回 | ドラフトアイデアの採点・判定 |
| キーワード精度分析(新規、本Issue) | 1回 | その日ヒットがあったキーワードのみ対象、サンプリングして送信 |
| **合計** | **3回/日** | |

- **RPD(20回/日)に対して3回/日**: 余裕は十分(約15%の消費)。将来的にデータソースが増えても、呼び出し**回数**自体は増えない(1日1回ずつのまま)ため、RPDへの影響はない
- **TPM(250,000トークン/分)に対する影響**: 現在のキーワード数は19個(HN 9個、Bluesky 10個)。各キーワードから最大10件サンプリングしても最大190件の投稿テキスト(1件あたり概ね100〜300文字 ≒ 50〜150トークン)を1回のプロンプトに含める想定で、概算 2〜3万トークン程度。250,000 TPMに対して十分な余裕がある
- **データソースが増えた場合の見通し**: ユーザーが懸念している通り、ソースが増えるとヒット件数・キーワード数が増え、1回あたりのプロンプトサイズ(トークン数)は増加する。ただし「キーワードごとに最大N件サンプリングする」設計を維持する限り、プロンプトサイズは線形にしか増えず、当面(数倍規模になっても)TPM上限に達する可能性は低い。将来的にサンプリング件数の見直しや、キーワード単位でのバッチ分割が必要になった場合は、その時点で再検討する

### 結論

**実現可能。** 1日2回のGemini呼び出し(アイデア生成+キーワード分析)は無料枠(20 RPD)に対して十分小さく、当面のデータ規模拡大でもTPM上限に抵触する可能性は低い。
