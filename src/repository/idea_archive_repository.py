import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

from model.idea import BusinessIdea


class IdeaArchiveRepository:
    def __init__(self, footprints_dir: str) -> None:
        self._ideas_dir = Path(footprints_dir) / "ideas"
        self._ideas_dir.mkdir(parents=True, exist_ok=True)

    def save(self, ideas: list[BusinessIdea], today: date | None = None) -> None:
        today = today or date.today()
        payload = [asdict(idea) for idea in ideas]
        (self._ideas_dir / f"{today.isoformat()}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2)
        )
        (self._ideas_dir / f"{today.isoformat()}.md").write_text(self._to_markdown(ideas, today))

    def _to_markdown(self, ideas: list[BusinessIdea], today: date) -> str:
        lines = [f"# スモールビジネスアイデア ({today.isoformat()})", ""]
        for idea in ideas:
            lines.append(f"## {idea.idea}")
            lines.append("### 課題")
            lines.extend(f"- {line}" for line in idea.pain_point)
            lines.append("### 初期検証方法")
            lines.extend(f"- {line}" for line in idea.validation_step)
            lines.append("### 元ネタ")
            lines.extend(f"- {url}" for url in idea.source_urls)
            lines.append("")
        return "\n".join(lines)
