"""Parse the commented JSON configuration and report recoverable errors."""
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class Level:
    """Dimensions and duration for one stage."""

    width: int = 15
    height: int = 11
    seconds: int = 110


@dataclass(frozen=True)
class Config:
    """Resolved configuration values shared by both modes."""

    levels: tuple[Level, ...] = (Level(),) * 10
    seed: int = 42
    lives: int = 3
    points_per_pacgum: int = 10
    points_per_super_pacgum: int = 50
    points_per_ghost: int = 200
    power_seconds: int = 8
    respawn_seconds: int = 6
    warlord_cooldown: int = 12
    cheat_mode: bool = False
    enable_traps: bool = True
    enable_enemy_abilities: bool = True
    maze_source: str = "external"
    highscore_filename: Path = Path("highscores.json")
    enemy_fov: int = 120
    enemy_range: int = 3


def load(path: Path, warn: Callable[[str], None]) -> Config:
    """Load settings, replacing invalid or omitted settings with defaults."""
    raw = path.read_text(encoding="utf-8-sig")
    data = json.loads("\n".join(
        "" if line.lstrip().startswith("#") else line
        for line in raw.splitlines()
    ))
    if not isinstance(data, dict):
        warn("Configuration must be an object. Using defaults.")
        data = {}

    def integer(values: dict[str, object], name: str, default: int,
                low: int, high: int) -> int:
        value = values.get(name)
        if isinstance(value, int) and type(value) is int:
            if low <= value <= high:
                return value
        warn(f"{name} must be an integer in {low}..{high}. Using {default}.")
        return default

    def flag(name: str, default: bool) -> bool:
        value = data.get(name)
        if isinstance(value, bool):
            return value
        warn(f"{name} must be true or false. Using {default}.")
        return default

    def dimensions(values: dict[str, object], base: Level) -> Level:
        return Level(integer(values, "width", base.width, 9, 27),
                     integer(values, "height", base.height, 7, 19),
                     integer(values, "level_max_time", base.seconds, 15, 900))

    base = dimensions(data, Level())
    levels = data.get("levels", [])
    if not isinstance(levels, list) or len(levels) > 40:
        warn("levels must be an array of at most 40 entries. Using defaults.")
        levels = []
    parsed = []
    for spec in levels:
        if not isinstance(spec, dict):
            warn("A level must be an object. Using the global settings.")
            parsed.append(base)
        else:
            parsed.append(dimensions({**data, **spec}, base))
    parsed.extend([base] * max(0, 10 - len(parsed)))
    source = data.get("maze_source", "external")
    if source not in ("external", "fixture"):
        warn("maze_source must be external or fixture. Using external.")
        source = "external"
    filename = data.get("highscore_filename", "highscores.json")
    if (not isinstance(filename, str) or not filename.strip()
            or "\0" in filename):
        warn("Invalid highscore_filename. Using highscores.json.")
        filename = "highscores.json"
    return Config(
        tuple(parsed),
        integer(data, "seed", 42, 0, 2**63 - 1),
        integer(data, "lives", 3, 1, 9),
        integer(data, "points_per_pacgum", 10, 0, 10000),
        integer(data, "points_per_super_pacgum", 50, 0, 10000),
        integer(data, "points_per_ghost", 200, 0, 10000),
        integer(data, "power_seconds", 8, 1, 60),
        integer(data, "respawn_seconds", 6, 1, 90),
        integer(data, "warlord_cooldown", 12, 3, 60),
        flag("cheat_mode", False), flag("enable_traps", True),
        flag("enable_enemy_abilities", True), str(source),
        path.parent / filename,
        integer(data, "enemy_fov", 120, 1, 360)
        if "enemy_fov" in data else 120,
        integer(data, "enemy_range", 3, 1, 27)
        if "enemy_range" in data else 3,
    )
