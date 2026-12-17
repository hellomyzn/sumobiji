# glossary.md (ユビキタス言語定義)

## ドメイン用語

| 用語 | 定義 |
|---|---|
| ペイン (Pain) | SNS・フォーラム上の投稿から読み取れる、生活者・事業者が抱える課題・不満・欲求 |
| シグナル (Signal) | ペインの存在を示唆する投稿そのもの。検索キーワードにヒットした`CollectedPost` |
| 既読ID (Seen ID) | 過去に処理済みで、再度LLM分析・通知の対象にしない投稿のID |
| ソース (Source) | データ収集元を表す識別子。現状は`hackernews` / `bluesky` |
| アイデア (BusinessIdea) | LLMがシグナルから生成した、スモールビジネスの提案(課題・提案内容・初期検証方法のセット) |
| フットプリント (footprints) | 個人のデータアーカイブ用の別リポジトリ。本プロジェクトの収集データ・既読ID・アイデア履歴の永続化先 |

## 英語・日本語対応表

| 英語 | 日本語 | コード上の名称 |
|---|---|---|
| Collected Post | 収集した投稿 | `CollectedPost` |
| Business Idea | ビジネスアイデア | `BusinessIdea` |
| Pain Point | 課題・ペイン | `pain_point` |
| Validation Step | 初期検証方法 | `validation_step` |
| Seen / Dedup | 既読・重複除外 | `seen_post_repository` |
| Raw Archive | 生データアーカイブ | `raw_archive_repository` |
| Idea Archive | アイデア履歴アーカイブ | `idea_archive_repository` |

## コード上の命名規則(要点)

詳細は`development-guidelines.md`を参照。

- Repository: `XxxRepository`(例: `HackernewsRepository`)
- Service: `XxxService`(例: `AnalyzerService`)
- Controller: `XxxController`(例: `DailyController`)
- データクラス: 名詞単数形(例: `CollectedPost`, `BusinessIdea`)
