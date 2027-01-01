"""Compare Classic rosters on identical generated boards and player inputs."""
from dataclasses import replace
from math import dist
from pathlib import Path
from random import Random

from core.config import Config, load
from core.engine import STEP, Cheat, EnemyState, Engine
from core.maze import Cell, Direction
from core.maze_adapter import ExternalMaze


def sample(config: Config, level: int, seed: int) -> tuple[float, int, float]:
    """Measure chase time, contact entries and first unshielded contact."""
    game = Engine(config, ExternalMaze(), rng=Random(99))
    # Keep the generated first board and change only the Classic roster.
    game.level = level-1
    game.toggle_cheat_mode()
    game.cheat(Cheat.SAFE)
    game.reset_level(reuse_maze=True)
    rng = Random(seed)
    previous: Cell | None = None
    chased = contacts = 0
    touching = False
    first = 12.
    for tick in range(round(12/STEP)):
        if game.player.target is None:
            cell = game.player.cell
            legal = [d for d in Direction if game.maze.step(cell, d) != cell
                     and d.from_cell(cell) not in game.supers]
            forward = [d for d in legal if d.from_cell(cell) != previous]
            game.direction(rng.choice(forward or legal or list(Direction)))
            previous = cell
        game.update()
        chased += any(e.mode == EnemyState.CHASE for e in game.enemies)
        overlap = any(dist(e.body.position, game.player.position) < .34
                      for e in game.enemies)
        contacts += int(overlap and not touching)
        if overlap and tick*STEP > game.shield_until:
            first = min(first, tick*STEP)
        touching = overlap
    return chased*STEP, contacts, first


if __name__ == "__main__":
    base = load(Path("config.json"), print)
    for stage in (1, 2):
        results = [sample(replace(base, seed=42+i//6), stage, i)
                   for i in range(48)]
        times, hits, starts = zip(*results)
        print(f"Level {stage}  chase {sum(times)/48:.2f}s  "
              f"contacts {sum(hits)}  first {sum(starts)/48:.2f}s")
