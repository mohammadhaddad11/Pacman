"""Acceptance checks for the CLI, configuration, and score storage."""
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys

import pytest

from app.highscores import Score, Scores, valid_name
from core.config import Config, Level, load

ROOT = Path(__file__).resolve().parents[1]


def test_commented_config_overrides_and_safe_defaults(tmp_path: Path) -> None:
    """Read comments, inherit levels, and report invalid fields precisely."""
    path = tmp_path / "custom-settings.txt"
    path.write_text(
        '  # A comment\n{"width":14,"height":99,"lives":true,\n'
        ' "cheat_mode":"true","points_per_pacgum":0, "unknown":42,\n'
        ' "levels":[{"height":10,"level_max_time":25},false],\n'
        ' "highscore_filename":"scores#daily.json"}', encoding="utf-8",
    )
    notices: list[str] = []
    config = load(path, notices.append)
    assert config.levels == (Level(14, 10, 25),) + (Level(14, 11),) * 9
    assert config.lives == 3 and not config.cheat_mode
    assert config.points_per_pacgum == 0
    assert config.highscore_filename == tmp_path / "scores#daily.json"
    assert all(any(name in notice for notice in notices)
               for name in ("height", "lives", "cheat_mode", "level"))
    assert not any("unknown" in notice for notice in notices)


def test_nonobject_config_gets_defaults(tmp_path: Path) -> None:
    """Handle valid JSON with a wrong root shape as an empty configuration."""
    path = tmp_path / "config.json"
    path.write_text("[]", encoding="utf-8")
    notices: list[str] = []
    assert load(path, notices.append) == replace(
        Config(), highscore_filename=tmp_path / "highscores.json"
    )
    assert notices[0] == "Configuration must be an object. Using defaults."


@pytest.mark.parametrize("arguments, expected", [
    ((), "Usage:"),
    (("one", "two"), "Usage:"),
    (("absent.json",), "Could not load configuration:"),
    (("broken.json",), "Could not load configuration:"),
    (("encoding.json",), "Could not load configuration:"),
    (("nested.json",), "Could not load configuration:"),
])
def test_cli_errors_return_clear_diagnostic(
    tmp_path: Path, arguments: tuple[str, ...], expected: str,
) -> None:
    """Run the actual launcher for missing args, files, and malformed input."""
    (tmp_path / "broken.json").write_text('{ "width": ', encoding="utf-8")
    (tmp_path / "encoding.json").write_bytes(b"\xff")
    (tmp_path / "nested.json").write_text("[" * 5000 + "invalid")
    result = subprocess.run(
        [sys.executable, str(ROOT / "pac-man.py"), *arguments],
        cwd=tmp_path, capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 2
    assert expected in result.stderr and "Traceback" not in result.stderr


@pytest.mark.parametrize("name, expected", [
    ("A", True), ("Courier 42", True), ("", False), ("  ", False),
    ("a" * 11, False), ("Courier-42", False), ("Courier\n", False),
])
def test_score_name_rules(name: str, expected: bool) -> None:
    """Apply the ten-character, alphanumeric or space validation."""
    assert valid_name(name) is expected


def test_score_table_persists_top_ten_and_ordered_ties(tmp_path: Path) -> None:
    """Persist a ranked capped list and reload it with a fresh instance."""
    path = tmp_path / "scores.json"
    notices: list[str] = []
    table = Scores(path, notices.append)
    assert not table.entries
    for points in range(12):
        table.record(Score(f"Courier{points}", points, "Classic"))
    table.record(Score("Second", 11, "Adventure"))
    reload = Scores(path, notices.append).entries
    assert reload[:2] == [Score("Courier11", 11, "Classic"),
                          Score("Second", 11, "Adventure")]
    assert [entry.score for entry in reload] == [11, 11, *range(10, 2, -1)]
    assert not notices


def test_scores_recover_from_corruption_and_invalid_entries(
    tmp_path: Path,
) -> None:
    """Skip bad rows, default old entries to Classic and replace bad JSON."""
    path = tmp_path / "scores.json"
    notices: list[str] = []
    path.write_text(json.dumps([
        {"name": "Old", "score": 12},
        {"name": "Invalid!", "score": 80}, {"name": "No", "score": -1},
        {"name": "Boolean", "score": True}, {"name": "Float", "score": 3.0},
        {"name": "Odd", "score": 66, "mode": "unknown"}, None,
    ]), encoding="utf-8")
    table = Scores(path, notices.append)
    assert table.entries == [Score("Old", 12, "Classic")]
    path.write_text("{", encoding="utf-8")
    table = Scores(path, notices.append)
    assert not table.entries and "Could not read highscores" in notices[-1]
    with pytest.raises(ValueError, match="Invalid highscore"):
        table.record(Score("Runner", -1, "Classic"))
    table.record(Score("Runner", 5, "Classic"))
    assert Scores(path, notices.append).entries == [
        Score("Runner", 5, "Classic")
    ]


def test_score_write_failure_does_not_discard_last_table(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Keep the on-disk and in-memory scores if replacement fails."""
    path = tmp_path / "scores.json"
    table = Scores(path, lambda _: None)
    original = Score("Original", 2, "Classic")
    table.record(original)
    before = path.read_bytes()

    def denied(self: Path, other: Path) -> Path:
        raise PermissionError(other)

    monkeypatch.setattr(Path, "replace", denied)
    with pytest.raises(PermissionError):
        table.record(Score("Runner", 5, "Classic"))
    assert path.read_bytes() == before
    assert table.entries == [original]
    assert list(tmp_path.iterdir()) == [path]
