"""Acceptance scenarios for the shared engine running Classic rules."""
from collections import deque
from math import ceil
from random import Random

import pytest

from core.config import Config, Level
from core.engine import (
    ENEMY_STEPS, PLAYER_STEP, STEP, Cheat, EnemyState, Engine, Motion, Phase,
)
from core.maze import Cell, Direction
from core.maze_adapter import ExternalMaze, FixtureMaze


def tick(game: Engine, seconds: float) -> None:
    """Advance a controlled scenario using production simulation steps."""
    for _ in range(ceil(seconds / STEP)):
        game.update()


def walk(game: Engine, direction: Direction) -> None:
    """Move across one edge using the normal input and update path."""
    game.direction(direction)
    tick(game, PLAYER_STEP)


@pytest.fixture
def game() -> Engine:
    """Use the static board for predictable, isolated rule scenarios."""
    return Engine(Config(), FixtureMaze())


def test_buffered_turn_keeps_interpolating_until_open() -> None:
    """Keep the current edge smooth until the buffered direction is legal."""
    game = Engine(Config(cheat_mode=True), FixtureMaze())
    game.cheat(Cheat.FREEZE)
    home = game.maze.center
    game.direction(Direction.RIGHT)
    game.update()
    row, col = game.snapshot().player.row, game.snapshot().player.col
    assert row == home[0] and home[1] < col < home[1] + 1
    game.direction(Direction.UP)
    tick(game, 2 * PLAYER_STEP + STEP)
    assert game.player.cell == (3, 6)
    assert game.player.target == (2, 6)
    assert game.score == 20


def test_contact_costs_one_life_and_preserves_progress(game: Engine) -> None:
    """Handle simultaneous hits, center respawn and the new shield."""
    walk(game, Direction.RIGHT)
    spent = game.player.cell
    assert spent not in game.gums
    game.time = game.shield_until
    for enemy in game.enemies[:2]:
        enemy.body = Motion(spent)
    game.desired = game.travel = None
    game.update()
    assert game.lives == 2 and game.player.cell == game.maze.center
    assert game.score == 10 and spent not in game.gums
    assert tuple(enemy.body.cell for enemy in game.enemies) == (
        game.maze.corners
    )
    game.enemies[0].body = Motion(game.player.cell)
    game.update()
    assert game.lives == 2 and game.snapshot().shielded


def test_power_applies_before_contact_and_defeated_enemy_returns(
    game: Engine,
) -> None:
    """Collect a corner relic on contact and respawn the ghost on time."""
    corner = game.maze.corners[0]
    enemy = game.enemies[0]
    game.started = True
    game.player = Motion(corner)
    game.time = game.shield_until
    game.update()
    assert game.score == 250 and game.lives == 3
    assert corner not in game.supers
    assert game.snapshot().power == pytest.approx(8)
    assert game.enemy_state(enemy) is EnemyState.RESPAWNING
    assert game.enemy_state(game.enemies[1]) is EnemyState.FRIGHTENED
    game.player = Motion(game.maze.center)
    game.time = enemy.respawn_at - 2 * STEP
    game.update()
    assert game.enemy_state(enemy) is EnemyState.RESPAWNING
    tick(game, 2 * STEP)
    assert enemy.respawn_at == 0 and enemy.body.cell == corner
    game.time = game.power_until - STEP / 2
    game.update()
    assert game.snapshot().power == 0
    assert game.enemy_state(enemy) is not EnemyState.FRIGHTENED
    assert game.score == 250


def test_frightened_ghost_can_reverse_to_flee(game: Engine) -> None:
    """A ghost can retreat along the edge it just used to approach."""
    origin = (0, 0)
    nearer = (0, 1)
    ghost = game.enemies[0]
    ghost.body = Motion(origin)
    game.started = True
    tick(game, ENEMY_STEPS[0])
    assert ghost.body.cell == nearer and ghost.body.target is None
    game.power_up()
    game.update()
    assert ghost.body.target == origin
    assert game.maze.distances(game.player.cell)[origin] > (
        game.maze.distances(game.player.cell)[nearer]
    )


def test_pause_freezes_movement_and_timers(game: Engine) -> None:
    """Snapshot both an in-flight actor and the power/run clocks on pause."""
    game.direction(Direction.RIGHT)
    game.update()
    game.enemies[0].respawn_at = 2
    game.power_up()
    game.pause()
    frozen = game.snapshot()
    tick(game, 3)
    assert game.snapshot() == frozen
    game.pause()
    game.update()
    assert game.phase is Phase.PLAY
    assert game.snapshot().remaining < frozen.remaining
    assert game.snapshot().power < frozen.power
    assert game.snapshot().player != frozen.player


def test_timeout_restarts_deadline_then_loses_last_life() -> None:
    """Lose one life per timeout and keep score and collected gems."""
    game = Engine(Config(lives=2), FixtureMaze())
    walk(game, Direction.RIGHT)
    remaining = frozenset(game.gums)
    game.time = game.deadline - STEP / 2
    game.update()
    assert game.phase is Phase.PLAY and game.lives == 1
    assert game.player.cell == game.maze.center
    assert game.snapshot().remaining == pytest.approx(
        game.config.levels[0].seconds
    )
    assert game.score == 10 and game.gums == remaining
    game.time = game.deadline - STEP / 2
    game.update()
    assert game.phase is Phase.LOSS and game.lives == 0
    assert game.score == 10


def test_cheats_are_config_gated_and_mark_review_runs(game: Engine) -> None:
    """Disabled commands change nothing; enabled commands have real effects."""
    original = game.snapshot()
    for cheat in Cheat:
        game.cheat(cheat)
    assert game.snapshot() == original and not game.assisted

    review = Engine(Config(cheat_mode=True), FixtureMaze())
    review.cheat(Cheat.SAFE)
    review.cheat(Cheat.FREEZE)
    review.cheat(Cheat.SPEED)
    review.cheat(Cheat.LIFE)
    review.cheat(Cheat.POWER)
    review.direction(Direction.RIGHT)
    tick(review, PLAYER_STEP * .7)
    assert review.player.cell != review.maze.center
    assert review.lives == 4 and review.powered and review.assisted
    assert review.snapshot().cheats == ("SAFE", "FREEZE", "FAST")
    assert tuple(enemy.body.position for enemy in review.enemies) == (
        review.maze.corners
    )
    review.time = review.deadline - STEP / 2
    review.update()
    assert review.lives == 4 and review.snapshot().remaining > 0
    review.cheat(Cheat.SKIP)
    assert review.level == 1 and review.lives == 4 and review.score > 0


def test_invincibility_prevents_enemy_damage() -> None:
    """Review invincibility protects the player outside the respawn shield."""
    review = Engine(Config(cheat_mode=True), FixtureMaze())
    review.cheat(Cheat.SAFE)
    review.time = review.shield_until
    review.started = True
    review.enemies[0].body = Motion(review.player.cell)
    review.update()
    assert review.lives == 3 and review.score == 0
    review.cheat(Cheat.SAFE)
    review.update()
    assert review.lives == 2


def next_gem_step(game: Engine) -> Direction:
    """Find the first direction along a shortest route to a remaining gem."""
    maze, origin = game.maze, game.player.cell
    queue: deque[tuple[Cell, Direction | None]] = deque([(origin, None)])
    seen = {origin}
    while queue:
        cell, first = queue.popleft()
        if cell in game.gums:
            assert first is not None
            return first
        for direction in Direction:
            neighbor = maze.step(cell, direction)
            if neighbor not in seen:
                seen.add(neighbor)
                queue.append((neighbor, first or direction))
    raise AssertionError("No route to an ordinary gem")


def test_collecting_ten_assigned_mazes_wins_with_score_and_lives() -> None:
    """Finish ten complete external boards through movement and collection."""
    pytest.importorskip("mazegenerator")
    config = Config(cheat_mode=True, levels=(Level(),) * 10)
    game = Engine(config, ExternalMaze(), rng=Random(21))
    game.cheat(Cheat.SAFE)
    game.cheat(Cheat.FREEZE)
    expected = 0
    steps = 0
    for level in range(10):
        assert game.level == level and game.phase is Phase.PLAY
        expected += len(game.gums) * config.points_per_pacgum
        while game.level == level and game.phase is Phase.PLAY:
            walk(game, next_gem_step(game))
            steps += 1
            assert steps < 4000
        assert game.lives == config.lives and game.score >= expected
    assert game.phase is Phase.WIN
    assert game.assisted and not game.gums
