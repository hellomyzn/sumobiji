"""`make keyword`のステップA。footprints/sumobiji/keyword_analysis/keyword_scores.json(累積データ)を
集計し、REMOVE候補/KEEP/WATCHに分類してlatest_report.mdを出力する。LLMは使わない、純粋な集計処理。
"""

import json
import os
import sys
from pathlib import Path

MIN_DATA_DAYS = 3
NOISE_RATE_REMOVE_THRESHOLD = 0.5
IDEA_LINK_SCORE_REMOVE_THRESHOLD = 1.0


def main() -> None:
    footprints_dir = Path(os.environ["FOOTPRINTS_DIR"])
    scores_path = footprints_dir / "keyword_analysis" / "keyword_scores.json"

    if not scores_path.exists():
        print(f"[NG] {scores_path} が見つかりません。まだ分析データがありません。")
        sys.exit(1)

    cumulative: dict[str, list[dict]] = json.loads(scores_path.read_text())
    classified = {keyword: _classify(entries) for keyword, entries in cumulative.items()}

    report = _build_report(classified)
    report_path = footprints_dir / "keyword_analysis" / "latest_report.md"
    report_path.write_text(report)

    print(report)
    print(f"\nレポートを {report_path} に保存しました。")


def _classify(entries: list[dict]) -> dict:
    data_days = len(entries)
    avg_noise_rate = sum(e["noise_rate"] for e in entries) / data_days
    avg_idea_link_score = sum(e["idea_link_score"] for e in entries) / data_days
    total_hit_count = sum(e["hit_count"] for e in entries)

    if data_days < MIN_DATA_DAYS:
        classification = "WATCH"
    elif (
        avg_noise_rate >= NOISE_RATE_REMOVE_THRESHOLD
        and avg_idea_link_score < IDEA_LINK_SCORE_REMOVE_THRESHOLD
    ):
        classification = "REMOVE"
    else:
        classification = "KEEP"

    return {
        "classification": classification,
        "data_days": data_days,
        "avg_noise_rate": avg_noise_rate,
        "avg_idea_link_score": avg_idea_link_score,
        "total_hit_count": total_hit_count,
    }


def _build_report(classified: dict[str, dict]) -> str:
    lines = ["# キーワード評価レポート", ""]
    for label in ("REMOVE", "WATCH", "KEEP"):
        lines.append(f"## {label}")
        matched = {k: v for k, v in classified.items() if v["classification"] == label}
        if not matched:
            lines.append("- なし")
        for keyword, stat in matched.items():
            lines.append(
                f'- "{keyword}": データ{stat["data_days"]}日分 / '
                f'累計ヒット{stat["total_hit_count"]}件 / '
                f'平均ノイズ率{stat["avg_noise_rate"]:.0%} / '
                f'平均アイデア紐付きスコア{stat["avg_idea_link_score"]:.1f}'
            )
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    main()
