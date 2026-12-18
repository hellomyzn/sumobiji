---
description: footprintsに溜まった未精査のビジネスアイデアを批評し、別Discordチャンネルに投稿する(Stage2)
---

# /review-ideas (Stage2: ローカルでのビジネスアイデア精査)

**重要:** このコマンドはAPIコストをかけないことが目的。追加のLLM API呼び出しは行わず、**あなた自身(Claude Code)の推論**で精査を行うこと。Discord Webhook URLなど`.env`から読んだ値は、ターミナル出力・チャット上に平文で表示しないこと。

## ステップ1: 設定読み込み

1. リポジトリ直下の`.env`を読み、`FOOTPRINTS_DIR`と`DISCORD_REVIEW_WEBHOOK_URL`の値を取得する(値そのものは出力しない)。
2. いずれかが空の場合は、ユーザーに「`.env`に`DISCORD_REVIEW_WEBHOOK_URL`を設定してください」と伝えて終了する。
3. `footprints`リポジトリ(`$FOOTPRINTS_DIR`の親ディレクトリ)で`git pull`を実行する。GitHub Actionsが自動精査(Gemini)で先に`reviewed/<run_at>.json`を書き込んでいる場合があるため、ローカルのクローンを最新化してから未精査分を判定する。

## ステップ2: 未精査の実行(ファイル名=実行時刻)を特定

ファイル名は`ideas/`・`reviewed/`とも実行時刻(例: `2026-12-18T09-00-00`)で、1回の実行ごとに1ファイルになる(同じ日に複数回実行されていても、それぞれ別ファイル)。

1. `$FOOTPRINTS_DIR/ideas/*.json` のファイル名一覧(拡張子を除いた部分、以下「ファイル名」)を取得する。
2. `$FOOTPRINTS_DIR/reviewed/*.json` のファイル名一覧を取得する。
3. ideasにあってreviewedにないファイル名(=未精査の実行)を古い順にリストアップする。
4. 未精査の実行が0件なら「精査対象のアイデアはありません」とユーザーに伝えて終了する。

## ステップ3: 各実行のアイデアを精査

未精査の実行ごとに、以下を行う。

1. `$FOOTPRINTS_DIR/ideas/<ファイル名>.json` を読み込む(`pain_point: list[str]`, `idea: str`, `validation_step: list[str]`, `source_urls: list[str]`を持つ配列)。
2. 各アイデアについて、`source_urls`のうち1〜2件を`WebFetch`で確認し、投稿の文脈(本当にそのペインが存在するか、既に競合サービスが話題になっていないか等)を把握する。全URLを律儀に全部見る必要はない。
3. 各アイデアを以下の観点で1〜5点で採点し、総合判定(`pursue` / `maybe` / `drop`)とその理由(2〜3文)をつける。
   - 市場トレンド適合性
   - 実現可能性
   - 需要の根拠(投稿の中身・反応から見て、本当にペインが強そうか)
   - 差別化(既存サービスとの違いがあるか)
4. 総合点(4項目合計、最大20点)の降順でアイデアを並べ替える。

## ステップ4: Discordへ投稿

1件のメッセージに全部詰め込まない(Issue #1の反省を踏まえる)。以下の形式で、**ヘッダー1通 + アイデアごとに1通**、複数メッセージに分けて投稿する。メッセージ間は1秒程度間隔を空ける(Discord Webhookのレート制限対策)。

見出しは`#`(タイトル)と`###`(セクション見出し)で大きさに変化をつけ、課題・検証方法・批評は改行+箇条書き(`-`)にする(段落でベタ書きしない)。

投稿は`curl`で`$DISCORD_REVIEW_WEBHOOK_URL`に対して行う(`{"content": "..."}`形式、embedは使わずMarkdownで装飾する)。

ヘッダーメッセージ例:
```
# 🔍 アイデア精査結果 (<run_atを"YYYY-MM-DD HH:MM"形式にしたもの>)
<件数>件を精査しました
```

アイデアごとのメッセージ例:
```
# [<総合点>/20] <idea>
> **判定: <pursue/maybe/drop>**

### 課題
- <pain_pointの要点1>
- <pain_pointの要点2>

### 初期検証方法
- <validation_stepの要点1>

### 採点
- トレンド適合性: <n>/5
- 実現可能性: <n>/5
- 需要の根拠: <n>/5
- 差別化: <n>/5

### 批評
- <reasoningの要点1>
- <reasoningの要点2>

### 元ネタ
- <source_url_1>
- <source_url_2>
```

## ステップ5: 精査済みとして記録

その実行の全メッセージ投稿が成功したら、`$FOOTPRINTS_DIR/reviewed/<ファイル名>.json`(ファイル名はステップ2で特定した`ideas/<ファイル名>.json`と同じもの)に以下の形式で保存する(投稿に失敗した場合は書き込まず、次回`/review-ideas`実行時に再試行できるようにする)。

```json
{
  "reviewed_at": "<ISO8601タイムスタンプ>",
  "reviews": [
    {
      "idea": "...",
      "pain_point": ["..."],
      "validation_step": ["..."],
      "source_urls": ["..."],
      "scores": {"trend_fit": 4, "feasibility": 3, "demand_evidence": 4, "differentiation": 3},
      "total_score": 14,
      "verdict": "pursue",
      "reasoning": "批評は箇条書きにせず1〜2文の要約でよい"
    }
  ]
}
```

## ステップ6: 完了報告

精査した実行数・アイデア数・上位の判定(pursue件数など)を簡潔にユーザーへ報告する。Discord投稿内容を再度チャットに貼り直す必要はない。
