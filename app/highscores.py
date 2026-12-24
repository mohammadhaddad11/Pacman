"""Load and atomically replace the persistent ranked score table."""
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from typing import Callable

NAME = re.compile(r"[a-zA-Z0-9 ]{1,10}")


@dataclass(frozen=True)
class Score:
    """A validated scoreboard entry."""

    name: str
    score: int
    mode: str


def valid_name(name: str) -> bool:
    """Accept one to ten ASCII letters, digits or spaces with visible text."""
    return bool(name.strip() and NAME.fullmatch(name))


class Scores:
    """Track the top ten across sessions and surface file failures."""

    def __init__(self, path: Path, warn: Callable[[str], None]) -> None:
        """Load the table at startup."""
        self.path, self.warn = path, warn
        self.entries = self.read()

    def read(self) -> list[Score]:
        """Recover an empty or partially valid table from malformed data."""
        try:
            rows = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return []
        except (OSError, ValueError, RecursionError) as error:
            self.warn(f"Could not read highscores: {error}")
            return []
        if not isinstance(rows, list):
            self.warn("Highscore file must contain a JSON array.")
            return []
        entries = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            name, score = row.get("name"), row.get("score")
            mode = row.get("mode", "Classic")
            if (isinstance(name, str) and valid_name(name)
                    and type(score) is int and score >= 0
                    and mode in ("Classic", "Adventure")):
                entries.append(Score(name, score, mode))
        return sorted(entries, key=lambda entry: -entry.score)[:10]

    def record(self, entry: Score) -> None:
        """Validate and save a result without truncating the original file."""
        if (not valid_name(entry.name) or type(entry.score) is not int
                or entry.score < 0
                or entry.mode not in ("Classic", "Adventure")):
            raise ValueError("Invalid highscore.")
        entries = [*self.read(), entry]
        rows = sorted(entries, key=lambda item: -item.score)[:10]
        scratch = None
        try:
            with NamedTemporaryFile(mode="w", encoding="utf-8", delete=False,
                                    dir=self.path.parent) as stream:
                scratch = Path(stream.name)
                json.dump([asdict(row) for row in rows], stream, indent=2)
                stream.write("\n")
            scratch.replace(self.path)
        finally:
            if scratch is not None:
                scratch.unlink(missing_ok=True)
        self.entries = rows
