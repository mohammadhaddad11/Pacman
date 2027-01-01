"""Verify bounded exploration, legal escapes and tactical priority."""
from random import Random

import pytest

from core.config import Config, Level
from core.engine import Cheat, EnemyState, Engine, Motion
from core.maze import Direction, Maze
from core.maze_adapter import ExternalMaze, FixtureMaze
from core.navigation import cycle_exit


def world() -> Engine:
    """Select the second roster on the reciprocal fixture."""
    game = Engine(Config(), FixtureMaze(), rng=Random(99))
    game.next_level()
    return game


def test_repeated_junction_and_priority() -> None:
    """Break a square circuit, unless chasing or guarding an ambush."""
    game = world()
    warrior, ice = game.enemies[1:3]
    loop = [(0, 1), (0, 0), (1, 0), (1, 1)]
    for e in (warrior, ice):
        e.body = Motion(loop[0])
        e.previous = loop[-1]
        e.trail = [(0, 2)]*3 + loop*2
        assert cycle_exit(e.trail, e.body.cell) == (0, 0)
        assert game.enemy_step(e) == (0, 2)
        e.mode = EnemyState.CHASE
        for goal in (loop[1], e.previous):
            e.seen = e.goal = goal
            assert game.enemy_step(e) == goal
    ice.mode = EnemyState.SEARCH
    ice.goal = ice.body.cell
    assert game.enemy_step(ice) == ice.body.cell


def test_exhaustion_and_dead_end() -> None:
    """Leave a fully visited search area and reverse only at the dead end."""
    game = world()
    game.maze = Maze.create([[13, 5, 5, 5, 5, 5, 7]], 7, 1)
    e = game.enemies[1]
    e.body = Motion((0, 3))
    e.seen = e.goal = (0, 0)
    e.mode = EnemyState.SEARCH
    e.sweeping = True
    e.previous = (0, 2)
    e.trail = [(0, c) for c in range(3)]
    assert game.enemy_step(e) == (0, 4)
    assert e.mode == EnemyState.WANDER and e.seen is None
    e.body = Motion((0, 6))
    e.previous = (0, 5)
    assert game.enemy_step(e) == e.previous


def test_sweep_ignores_hidden_player() -> None:
    """Investigate a clue even if the player turns down a different route."""
    game = world()
    e = game.enemies[1]
    e.body = Motion((0, 0), facing=Direction.RIGHT)
    game.player = Motion((0, 1))
    game.detect(e)
    game.time = .25
    game.detect(e)
    e.body = Motion((0, 1), facing=Direction.RIGHT)
    e.previous = (0, 0)
    e.trail = [(0, 2), (0, 1), (0, 0)]
    for hidden in ((6, 1), (6, 7)):
        game.player = Motion(hidden)
        game.detect(e)
        assert e.mode == EnemyState.SEARCH
        assert game.enemy_step(e) == (1, 1)
        assert e.sweeping and e.seen == (0, 1)


@pytest.mark.parametrize("seed", [1, 8, 42, 99, 210, 938])
def test_generated_routes(seed: int) -> None:
    """Traverse random boards and check decisions only at edge departures."""
    pytest.importorskip("mazegenerator")
    game = Engine(Config(levels=(Level(11, 7),)*10), ExternalMaze(),
                  rng=Random(seed))
    game.next_level()
    game.toggle_cheat_mode()
    game.cheat(Cheat.SAFE)
    game.direction(Direction.LEFT)
    warrior = game.enemies[1]
    departures = []
    for _ in range(1800):
        was_still = warrior.body.target is None
        game.update()
        if was_still and warrior.body.target is not None:
            departures.append(warrior.body.cell)
        assert warrior.trail == departures[-24:]
        for e in game.enemies:
            assert len(e.trail) <= 24
            if e.body.target is None:
                continue
            legal = game.maze.neighbors(e.body.cell)
            assert e.body.target in legal
            if (len(legal) > 1 and e.mode == EnemyState.WANDER
                    and e.body.progress < .04 and len(e.trail) > 1):
                assert e.body.target != e.trail[-2]
    assert departures
