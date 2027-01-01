"""Exercise Classic profiles with controlled observations and seeded runs."""
from random import Random

import pytest

from core.config import Config
from core.difficulty import DEFAULT, DIFFICULTY
from core.engine import EnemyState, Engine, Motion
from core.maze import Direction
from core.maze_adapter import FixtureMaze
from core.personalities import STANDARD, Strategy, forecast


def stage(number: int) -> Engine:
    """Load the same connected corridors for all difficulty comparisons."""
    game = Engine(Config(), FixtureMaze(), rng=Random(77))
    game.level = number-1
    game.reset_level()
    return game


def test_progression() -> None:
    """Keep the ten-stage curve increasing and reserve unapproved stages."""
    assert set(DIFFICULTY) == set(range(1, 11))
    for n in range(1, 10):
        a, b = DIFFICULTY[n], DIFFICULTY[n+1]
        assert b.pace > a.pace and b.reaction < a.reaction
        assert b.reach > a.reach and b.angle > a.angle
        assert b.memory > a.memory and b.horizon >= a.horizon
    for n in range(3, 11):
        game = stage(n)
        assert game.difficulty == DEFAULT
        assert all(e.profile == STANDARD for e in game.enemies)


@pytest.mark.parametrize("level", [1, 2])
def test_acquisition_and_expiry(level: int) -> None:
    """Short glimpses do not accumulate and hidden movement cannot retarget."""
    for slot in range(4):
        game = stage(level)
        e = game.enemies[slot]
        e.body = Motion((0, 0), facing=Direction.RIGHT)
        game.player = Motion((0, 2), (0, 3), .2, Direction.RIGHT)
        game.detect(e)
        assert e.seen is None
        game.time = .04
        game.player = Motion((6, 8))
        game.detect(e)
        game.player = Motion((0, 2), (0, 3), .2, Direction.RIGHT)
        game.time = .25
        game.detect(e)
        assert e.seen is None
        game.time += e.profile.reaction*game.difficulty.reaction
        game.detect(e)
        assert e.mode == EnemyState.CHASE and e.seen == (0, 2)
        if e.profile.strategy == Strategy.LEAD:
            assert e.goal == (0, 3)
        goal = e.goal
        for hidden in ((6, 7), (5, 1)):
            game.player = Motion(hidden)
            game.time += .1
            game.detect(e)
            assert e.mode == EnemyState.SEARCH and e.goal == goal
            assert game.enemy_step(e) == (0, 1)
        game.time = e.expires
        game.detect(e)
        assert e.mode == EnemyState.WANDER and e.goal is None


def test_fire_and_brute() -> None:
    """Bursts have a cooldown and the brute watches a clue for longer."""
    game = stage(1)
    green, red, fire, _ = game.enemies
    for e in (green, red, fire):
        e.body = Motion((0, 0), facing=Direction.RIGHT)
        game.detect(e)
    game.player = Motion((0, 2))
    for t in (1., 1.2):
        game.time = t
        for e in (green, red, fire):
            game.detect(e)
    assert red.expires > fire.expires > green.expires
    fast = game.pace(fire)
    game.time += .5
    game.detect(fire)
    assert game.pace(fire) < fast
    game.time = fire.burst_ready
    game.detect(fire)
    assert game.pace(fire) == fast
    game.power_up()
    assert game.pace(fire) == .8 and fire.goal is None


def test_scout_sweep_ambush_and_escape() -> None:
    """Differentiate scouting, pursuit beyond a clue and route prediction."""
    game = stage(2)
    bat, warrior, ice, curse = game.enemies
    assert bat.sight and ice.sight
    assert bat.sight.enemy_fov > ice.sight.enemy_fov
    bat.trail.extend([(0, 1), (0, 2), (0, 1)])
    assert game.enemy_step(bat) == (1, 0)
    warrior.mode = EnemyState.SEARCH
    warrior.seen = warrior.goal = warrior.body.cell
    assert game.enemy_step(warrior) != warrior.goal and warrior.sweeping
    junction = forecast(game.maze, (3, 1), (0, 0), Direction.RIGHT,
                        ice.profile.strategy, 2)
    assert junction == (0, 1)
    ice.body = Motion(junction)
    ice.mode = EnemyState.SEARCH
    ice.seen, ice.goal = (0, 0), junction
    assert game.enemy_step(ice) == junction
    bend = forecast(game.maze, (3, 1), (0, 0), Direction.UP,
                    curse.profile.strategy, 2)
    assert bend == (0, 2)
    assert forecast(game.maze, (3, 1), (0, 0), None,
                    curse.profile.strategy, 2) == (0, 0)


@pytest.mark.parametrize("level", [1, 2])
def test_replay(level: int) -> None:
    """Reproduce legal movement and keep four fixed corner homes."""
    first, second = stage(level), stage(level)
    for game in (first, second):
        assert tuple(e.home for e in game.enemies) == game.maze.corners
        game.direction(Direction.RIGHT)
    for _ in range(600):
        first.update()
        second.update()
        assert first.snapshot() == second.snapshot()
        for e in first.enemies:
            if e.body.target:
                assert e.body.target in first.maze.neighbors(e.body.cell)
