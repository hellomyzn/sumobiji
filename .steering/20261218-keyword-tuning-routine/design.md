# design.md (キーワードチューニングルーティンの確立)

## 実装アプローチ

既存の日次パイプライン(`daily_controller`)とは独立した、新しいエントリポイント・週次GitHub Actionsワークフローとして実装する。`src/tools/tune_keywords.py`が行っていた「閾値ベースの機械的分類(REMOVE/WATCH/KEEP)」は廃止し、`keyword_scores.json`の生データをそのままGeminiに渡して判断させる(過去の検証で、固定閾値による分類は`data_days<3`で実質無効化される・単純平均が歪むなどの欠陥が見つかっており、LLMに生データから直接判断させる方が実態に近い)。

## 変更するコンポーネント

### 新規

| ファイル | 役割 |
|---|---|
| `src/service/keyword_tuning_service.py` | `keyword_scores.json`を読み込み、Geminiにプロンプトを渡して構造化JSON(対応要否・提案)を取得・パースする |
| `src/repository/github_issue_repository.py` | GitHub REST API(`GITHUB_TOKEN`)でIssueを作成する |
| `src/controller/keyword_tuning_controller.py` | フェーズ制御(集計→Gemini提案→Issue作成→Discord通知) |
| `src/main_keyword_tuning.py` | 週次ワークフロー用のエントリポイント・DI配線(`main.py`と同じ形式、対象が違うだけ) |
| `model/keyword_tuning_result.py` | Geminiの構造化出力に対応するデータクラス(`action_required`, `summary`, `remove_candidates`, `watch`, `keep`) |
| `.github/workflows/keyword-tuning.yml` | 週次cronワークフロー |

### 変更

| ファイル | 変更内容 |
|---|---|
| `Makefile` | `keyword`ターゲットを削除 |
| `service/notify_service.py` | 週次キーワード評価用のDiscordメッセージ組み立てメソッドを追加(「週次キーワード評価」であることが分かる見出し、Issue作成時はURL+要約を含める) |
| `README.md` | `make keyword`節を削除し、週次自動チューニングの説明に差し替え |
| `docs/functional-design.md` | 週次ワークフローの節とMermaid図を追加 |

### 削除

- `src/tools/tune_keywords.py`(機械的分類ロジックごと廃止)
- `src/tests/`配下の対応するテスト(存在する場合)

## データフロー

```mermaid
sequenceDiagram
    participant Cron as GitHub Actions (週次cron)
    participant Footprints as footprints repo
    participant Service as keyword_tuning_service
    participant Gemini as Gemini API
    participant GH as GitHub Issues API
    participant Discord as Discord (KEYWORD webhook)

    Cron->>Footprints: checkout (読み取りのみ)
    Cron->>Service: 実行
    Service->>Footprints: keyword_scores.json を読み込み
    Service->>Gemini: 生データ+評価観点をプロンプトで送信
    Gemini-->>Service: 構造化JSON(action_required, summary, remove_candidates, watch, keep)
    alt action_required == true
        Service->>GH: Issue作成(keyword-tuningラベル, テンプレート本文)
        GH-->>Service: Issue URL
    end
    Service->>Discord: 週次評価結果を通知(Issue作成時はURL+要約を含む)
```

## Geminiプロンプト・出力スキーマ

- 入力: `keyword_scores.json`の全キーワード分の時系列データ(日付・hit_count・noise_rate・idea_link_score)をそのまま埋め込む。`config/keywords.py`の現行キーワード一覧も添付し、0ヒットのキーワードも「ヒットなし」として認識させる
- 指示: 「ノイズが多い/アイデアに繋がっていないキーワードの削除・言い換え・分割案」「様子見すべきもの」「良好なもの」に分類し、全体として`config/keywords.py`の見直しが必要かどうか(`action_required`)を判断させる
- 出力スキーマ(JSON):
  ```json
  {
    "action_required": true,
    "summary": "...",
    "remove_candidates": [
      {"keyword": "...", "hit_count": 20, "noise_rate": 1.0, "idea_link_score": 0.0, "suggestion": "削除", "reason": "..."}
    ],
    "watch": [{"keyword": "...", "reason": "..."}],
    "keep": [{"keyword": "...", "noise_rate": 0.1}]
  }
  ```
- パースは`review_service.py`と同じ方式(```json フェンス除去 → `json.loads` → 失敗時はログ+`action_required=false`扱いでフェイルセーフ)

## Issue作成

- `github_issue_repository.py`が`POST /repos/hellomyzn/sumobiji/issues`を`GITHUB_TOKEN`(ワークフローの`permissions: issues: write`で付与)を使って呼ぶ
- ラベル: `keyword-tuning`(初回実行前にリポジトリに作成しておく)
- タイトル: `[Keyword Tuning] {start_date}〜{end_date}週: キーワード見直し提案`
- 本文: `requirements.md`で確定したテンプレートに、Geminiの出力を埋め込んで生成

## Discord通知

- 既存の`DISCORD_KEYWORD_WEBHOOK_URL`を使う(新規Webhookは作らない)
- 見出しに「📅 週次キーワード評価」を明記し、日次Stage3の通知と区別する
- `action_required=true`の場合は本文にIssue URLと`summary`を含める。`false`の場合は「対応不要」である旨と簡単な理由のみ

## ワークフロー設計

- cron: `0 0 * * 6`(毎週土曜 09:00 JST)+ `workflow_dispatch`
- `daily.yml`と同じく`footprints`をcheckout(読み取りのみ、commitステップは不要)
- 新規に`permissions: issues: write`を追加
- 実行コマンド: `poetry run python main_keyword_tuning.py`
- 必要な環境変数: `GEMINI_API_KEY` / `GEMINI_MODEL` / `DISCORD_KEYWORD_WEBHOOK_URL` / `FOOTPRINTS_DIR` / `GITHUB_TOKEN`(Actions標準、`secrets.GITHUB_TOKEN`)/ `GITHUB_REPOSITORY`(Actions標準提供)

## 影響範囲

- `docs/architecture.md`: 外部サービス連携表に変更なし(Gemini/Discord/GitHub Actionsは既存。GitHub Issues APIの新規利用のみ追記)
- `docs/functional-design.md`: Stage3節の末尾に「週次キーワードチューニング」節を新規追加
- 無料枠への影響: Gemini呼び出しが週1回増えるのみ(日次3回+週次1回/7日、RPD上限に対して無視できる範囲)
