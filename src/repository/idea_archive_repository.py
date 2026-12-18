import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from config.settings import JST
from model.idea import BusinessIdea


class IdeaArchiveRepository:
    def __init__(self, footprints_dir: str) -> None:
        self._ideas_dir = Path(footprints_dir) / "ideas"
        self._ideas_dir.mkdir(parents=True, exist_ok=True)

    def save(self, ideas: list[BusinessIdea], run_at: datetime | None = None) -> None:
        run_at = run_at or datetime.now(JST)
        stem = run_at.strftime("%Y-%m-%dT%H-%M-%S")
        payload = [asdict(idea) for idea in ideas]
        (self._ideas_dir / f"{stem}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2)
        )
        (self._ideas_dir / f"{stem}.md").write_text(self._to_markdown(ideas, run_at))

    def _to_markdown(self, ideas: list[BusinessIdea], run_at: datetime) -> str:
        lines = [f"# スモールビジネスアイデア ({run_at.strftime('%Y-%m-%d %H:%M')})", ""]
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
