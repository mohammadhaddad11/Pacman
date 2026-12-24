"""Verify the assigned generator adapter and shared movement boundary."""
from math import ceil
from random import Random
from types import SimpleNamespace

import pytest

from core import maze_adapter
from core.config import Config, Level
from core.engine import PLAYER_STEP, STEP, Engine
from core.maze import Direction, Maze
from core.maze_adapter import ExternalMaze, FixtureMaze, MazeError


@pytest.fixture
def source() -> ExternalMaze:
    """Use the actual dependency when installed in the active environment."""
    pytest.importorskip("mazegenerator")
    return ExternalMaze()


def test_adapter_calls_public_constructor(
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """Read the constructor's maze property with non-perfect generation."""
    level = Level(9, 7)
    fixture = FixtureMaze().make(level, None)
    calls: list[dict[str, object]] = []

    def generate(**options: object) -> SimpleNamespace:
        calls.append(options)
        return SimpleNamespace(maze=fixture.masks)

    monkeypatch.setattr(maze_adapter, "import_module",
                        lambda _: SimpleNamespace(MazeGenerator=generate))
    assert ExternalMaze().make(level, 42) == fixture
    assert calls == [{"size": (9, 7), "perfect": False,
                      "entry_cell": (0, 0), "exit_cell": (8, 6), "seed": 42}]


@pytest.mark.parametrize("seed", [0, 42, 2**63 - 1])
def test_first_stage_seed_is_reproducible(
    source: ExternalMaze, seed: int
) -> None:
    """Make even configured seed zero independent of campaign randomness."""
    first = Engine(Config(seed=seed), source, rng=Random(1))
    second = Engine(Config(seed=seed), source, rng=Random(2))
    assert first.maze.masks == second.maze.masks
    first.next_level()
    second.next_level()
    assert first.maze.masks != second.maze.masks


def test_seed_zero_has_its_own_layout(source: ExternalMaze) -> None:
    """Keep seed zero distinct from the neighboring configured seed."""
    assert source.make(Level(), 0).masks != source.make(Level(), 1).masks


@pytest.mark.parametrize("width, height", [
    (9, 7), (13, 10), (14, 10), (14, 11), (15, 11),
    (16, 12), (26, 19), (27, 19),
])
def test_maze_topology_and_spawns(
    source: ExternalMaze, width: int, height: int
) -> None:
    """Check dimensions, closed borders, reciprocal edges and safe spawns."""
    level = Level(width, height)
    engine = Engine(Config(levels=(level,) * 10), source)
    maze = engine.maze
    assert (maze.width, maze.height) == (width, height)
    assert engine.player.cell == maze.center
    assert maze.center[0] in {(height - 1) // 2, height // 2}
    assert maze.center[1] in {(width - 1) // 2, width // 2}
    assert tuple(enemy.body.cell for enemy in engine.enemies) == maze.corners
    assert engine.supers == set(maze.corners)
    assert set(maze.distances(maze.center)) == maze.cells
    for row in range(height):
        for col in range(width):
            for direction in Direction:
                _, _, bit, opposing = direction.value
                nr, nc = direction.from_cell((row, col))
                wall = bool(maze.masks[row][col] & bit)
                if 0 <= nr < height and 0 <= nc < width:
                    assert wall == bool(maze.masks[nr][nc] & opposing)
                else:
                    assert wall
    assert sum(len(maze.neighbors(cell)) for cell in maze.cells) // 2 >= (
        len(maze.cells)
    )


def test_even_width_selects_open_middle_column(source: ExternalMaze) -> None:
    """Use the other middle cell when the provider blocks the preferred one."""
    maze = source.make(Level(14, 10), 42)
    assert maze.masks[5][7] == 15
    assert maze.center == (5, 6)


def test_core_movement_respects_walls(source: ExternalMaze) -> None:
    """Reject a closed edge at spawn and traverse an open edge."""
    engine = Engine(Config(), source)
    maze = engine.maze
    home = maze.center
    blocked = next(d for d in Direction if maze.step(home, d) == home)
    allowed = next(d for d in Direction if maze.step(home, d) != home)
    engine.direction(blocked)
    engine.update()
    assert engine.player.cell == home and engine.player.target is None
    engine.direction(allowed)
    for _ in range(ceil(PLAYER_STEP / STEP)):
        engine.update()
    assert engine.player.cell == maze.step(home, allowed)
    assert engine.score == engine.config.points_per_pacgum


def test_missing_dependency_is_actionable(monkeypatch: pytest.MonkeyPatch
                                          ) -> None:
    """Report the assigned dependency required for a normal launch."""
    def missing(name: str) -> None:
        raise ModuleNotFoundError(name)

    monkeypatch.setattr(maze_adapter, "import_module", missing)
    with pytest.raises(MazeError, match=r"Install .*mazegenerator"):
        ExternalMaze()


def test_invalid_external_walls_have_context(monkeypatch: pytest.MonkeyPatch
                                             ) -> None:
    """Reject invalid dimensions without falling back to the fixture."""
    monkeypatch.setattr(
        maze_adapter, "import_module",
        lambda _: SimpleNamespace(
            MazeGenerator=lambda **kwargs: SimpleNamespace(maze=[[0]])
        ),
    )
    with pytest.raises(MazeError, match=r"failed for 9x7.*dimensions"):
        ExternalMaze().make(Level(9, 7), 42)


def test_no_walkable_middle_cell_fails() -> None:
    """Reject boards without any geometrically central spawn."""
    with pytest.raises(MazeError, match="blocked player"):
        Maze.create([[15] * 9 for _ in range(7)], 9, 7)


def test_external_constructor_failure_has_context(
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """Translate an external failure to the application's maze error."""
    def broken(**options: object) -> None:
        raise RuntimeError("generator stopped")

    monkeypatch.setattr(maze_adapter, "import_module",
                        lambda _: SimpleNamespace(MazeGenerator=broken))
    with pytest.raises(MazeError, match=r"failed for 9x7.*generator stopped"):
        ExternalMaze().make(Level(9, 7), 42)
