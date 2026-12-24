"""Optional grid-based enemy attacks and predicted dungeon traps."""
from dataclasses import dataclass
from random import Random

from adventure.themes import Theme, for_level
from core.config import Config
from core.engine import Attack, Mark
from core.maze import Cell, Direction, Maze


@dataclass(frozen=True)
class DungeonEncounter:
    """Propose dungeon effects without mutating simulation state."""

    theme: Theme
    abilities: bool
    traps: bool
    warlord_cooldown: int
    seed: int

    def attack(self, slot: int, maze: Maze, origin: Cell,
               player: Cell) -> Attack | None:
        """Return a telegraphed maneuver when the enemy is in range."""
        if not self.abilities or origin == player:
            return None
        kind = self.theme.roster[slot]
        if kind == "brute":
            cells = around(maze, origin, 2)
            if player in cells:
                return Attack("smash", cells, 0.85, 0.22, 7)
        if kind in ("beast", "guardian"):
            for direction in Direction:
                ray = maze.ray(origin, direction)[:7]
                if player in ray:
                    if kind == "beast":
                        return Attack("charge", ray, 0.72,
                                      len(ray) * 0.085 + 0.15, 6, ray)
                    return Attack("beam", ray, 0.94, 0.46, 7.5)
        if kind == "warlord":
            if player in around(maze, origin, 6):
                cells = (player, *maze.neighbors(player)[:2])
                return Attack("curse", cells, 1.02, 0.72,
                              self.warlord_cooldown)
        return None

    def marks(self, maze: Maze, time: float) -> tuple[Mark, ...]:
        """Return phase-shifted timed traps away from all spawn cells."""
        if not self.traps or time < 5:
            return ()
        elapsed = time - 5
        phase = elapsed % 9
        if phase >= 2.15:
            return ()
        eligible = sorted(maze.cells - {*maze.corners, maze.center})
        if not eligible:
            return ()
        rng = Random(self.seed + int(elapsed // 9))
        cells = rng.sample(eligible, min(2, len(eligible)))
        if self.theme.trap == "dart":
            row, col = cells[0]
            for direction in Direction:
                _, _, wall, _ = direction.value
                if maze.masks[row][col] & wall:
                    opposite = tuple(Direction)[(tuple(Direction).index(
                        direction
                    ) + 2) % 4]
                    line = ((row, col), *maze.ray((row, col), opposite)[:2])
                    cells = [cell for cell in line if cell in eligible]
                    break
        return (Mark(tuple(cells), self.theme.trap, phase >= 1.05),)


def around(maze: Maze, origin: Cell, radius: int) -> tuple[Cell, ...]:
    """Find nearby cells by bounded corridor traversal."""
    seen = {origin}
    frontier = {origin}
    for _ in range(radius):
        frontier = {cell for prev in frontier for cell in maze.neighbors(prev)}
        frontier -= seen
        seen.update(frontier)
    return tuple(sorted(seen))


def campaign(config: Config) -> tuple[DungeonEncounter, ...]:
    """Build the optional policies used exclusively by Adventure Mode."""
    if not config.enable_enemy_abilities and not config.enable_traps:
        return ()
    return tuple(
        DungeonEncounter(for_level(index), config.enable_enemy_abilities,
                         config.enable_traps, config.warlord_cooldown, index)
        for index in range(1, len(config.levels) + 1)
    )
