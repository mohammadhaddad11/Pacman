"""Classic enemy profiles and level tuning, independent of sprite names."""
from dataclasses import dataclass
from enum import Enum, auto

from core.config import Config
from core.difficulty import Difficulty
from core.maze import Cell, Direction, Maze


class Strategy(Enum):
    """How a personality chooses a route or changes pace."""

    RANDOM = auto()
    BURST = auto()
    TRACK = auto()
    LEAD = auto()
    SCOUT = auto()
    AMBUSH = auto()
    SWEEP = auto()
    ESCAPE = auto()


@dataclass(frozen=True)
class Profile:
    """Individual modifiers relative to the current difficulty."""

    name: str
    strategy: Strategy
    memory: float = 1.
    pace: float = 1.
    angle: int = 0
    reaction: float = 1.
    burst_factor: float = 1.
    burst_duration: float = 0.
    burst_interval: float = 0.


# Clockwise from northwest, matching the existing actor and spawn slots.
ROSTERS = {
    1: (
        Profile("Green Slime", Strategy.RANDOM, memory=.42),
        Profile("Red Brute", Strategy.TRACK, memory=1.65),
        Profile("Fire Slime", Strategy.BURST, reaction=.45,
                burst_factor=1.30, burst_duration=.42, burst_interval=1.8),
        Profile("Black Guard", Strategy.LEAD, memory=1.2),
    ),
    2: (
        Profile("Normal Bat", Strategy.SCOUT, pace=1.08, angle=40),
        Profile("Skeletal Warrior", Strategy.SWEEP, memory=1.7),
        Profile("Ice Bat", Strategy.AMBUSH, memory=1.25),
        Profile("Cursed Creature", Strategy.ESCAPE, memory=1.4),
    ),
}


STANDARD = Profile("Standard", Strategy.TRACK)


@dataclass(frozen=True)
class Sight:
    """Resolved world-space cone, shared by detection and debug rendering."""

    enemy_range: float
    enemy_fov: int


def cone(config: Config, difficulty: Difficulty, profile: Profile) -> Sight:
    """Apply the level and personal modifiers to the configured base."""
    return Sight(config.enemy_range+difficulty.reach,
                 min(360, config.enemy_fov+difficulty.angle+profile.angle))


def forecast(maze: Maze, origin: Cell, seen: Cell, heading: Direction | None,
             strategy: Strategy, horizon: int) -> Cell:
    """Predict only from an observed heading, static exits and own location."""
    if heading is None or strategy not in (
            Strategy.LEAD, Strategy.AMBUSH, Strategy.ESCAPE):
        return seen
    if strategy == Strategy.AMBUSH:
        for cell in maze.ray(seen, heading)[:horizon]:
            if len(maze.neighbors(cell)) >= 3:
                return cell
        return seen
    if strategy == Strategy.LEAD:
        ray = maze.ray(seen, heading)
        return ray[min(horizon, len(ray))-1] if ray and horizon else seen

    # Follow likely exits even around bends, without reading queued inputs.
    last = seen[0]-heading.value[0], seen[1]-heading.value[1]
    current = seen
    visited = {last, current}
    for _ in range(horizon):
        exits = [c for c in maze.neighbors(current)
                 if c not in visited and c != origin]
        if not exits:
            break
        ahead = (2*current[0]-last[0], 2*current[1]-last[1])
        last, current = current, max(exits, key=lambda c: (
            len(maze.neighbors(c)), c == ahead,
            abs(c[0]-origin[0])+abs(c[1]-origin[1])))
        visited.add(current)
    return current
