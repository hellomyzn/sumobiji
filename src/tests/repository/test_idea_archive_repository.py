import json
from datetime import datetime

from model.idea import BusinessIdea
from repository.idea_archive_repository import IdeaArchiveRepository


def _idea() -> BusinessIdea:
    return BusinessIdea(
        pain_point=["pain"],
        idea="idea name",
        validation_step=["step"],
        source_urls=["https://example.com"],
    )


def test_save_writes_json_and_markdown_named_with_run_at(tmp_path):
    repo = IdeaArchiveRepository(str(tmp_path))
    run_at = datetime(2026, 12, 17, 9, 30, 15)

    repo.save([_idea()], run_at)

    ideas_dir = tmp_path / "ideas"
    json_path = ideas_dir / "2026-12-17T09-30-15.json"
    md_path = ideas_dir / "2026-12-17T09-30-15.md"
    assert json_path.exists()
    assert md_path.exists()

    payload = json.loads(json_path.read_text())
    assert payload[0]["idea"] == "idea name"
    assert "2026-12-17 09:30" in md_path.read_text()


def test_save_two_runs_same_day_produce_separate_files(tmp_path):
    repo = IdeaArchiveRepository(str(tmp_path))

    repo.save([_idea()], datetime(2026, 12, 17, 9, 0, 0))
    repo.save([_idea()], datetime(2026, 12, 17, 15, 0, 0))

    ideas_dir = tmp_path / "ideas"
    assert (ideas_dir / "2026-12-17T09-00-00.json").exists()
    assert (ideas_dir / "2026-12-17T15-00-00.json").exists()
