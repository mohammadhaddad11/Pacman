"""Check vision geometry and pursuit with the simulation grid."""
from math import sqrt

from core.config import Config
from core.engine import Engine, EnemyState, Motion
from core.maze import Direction, Maze
from core.maze_adapter import FixtureMaze
from core.sight import visible


def board(block: bool = False) -> Maze:
    """Make an open square with an optional wall east of center."""
    rows = [[(r == 0)+2*(c == 6)+4*(r == 6)+8*(c == 0)
             for c in range(7)] for r in range(7)]
    if block:
        rows[3][3] |= 2
        rows[3][4] |= 8
    return Maze.create(rows, 7, 7)


def test_cone() -> None:
    """Include the range and angle limits but reject points past them."""
    maze = board()

    def sees(r: float, c: float, config: Config = Config()) -> bool:
        return visible(maze, (3, 3), Direction.RIGHT, (r, c), config)

    assert sees(3, 6) and not sees(3.1, 6)
    assert sees(3+sqrt(3), 4) and not sees(4.74, 4)
    assert not sees(3, 2)
    assert not sees(3, 6, Config(enemy_range=2))
    assert sees(3, 2, Config(enemy_fov=360))


def test_walls() -> None:
    """Reject straight, diagonal, corner and reverse wall peeks."""
    for end in [(3., 5.), (3.6, 5.), (4., 4.)]:
        assert visible(board(), (3, 3), Direction.RIGHT, end, Config())
        assert not visible(board(True), (3, 3), Direction.RIGHT, end, Config())
        assert not visible(board(True), end, Direction.LEFT, (3, 3), Config())


def test_memory_and_escape() -> None:
    """Route to the last observation without following an unseen player."""
    game = Engine(Config(), FixtureMaze())
    game.level = 2  # Unmodified two-second baseline on Classic 3.
    game.maze = board(True)
    game.reset_actors()
    enemy = game.enemies[0]
    enemy.body = Motion((3, 2), facing=Direction.RIGHT)
    game.player = Motion((3, 3))
    game.detect(enemy)
    assert enemy.mode == EnemyState.CHASE
    assert game.enemy_step(enemy) == (3, 3)
    game.player = Motion((3, 4))
    game.time = 1.99
    game.detect(enemy)
    assert enemy.mode == EnemyState.SEARCH and enemy.seen == (3, 3)
    enemy.body = Motion((3, 4), facing=Direction.LEFT)
    game.player = Motion((3, 6))
    assert game.enemy_step(enemy) in {(2, 4), (4, 4)}
    game.time = 2
    game.detect(enemy)
    assert enemy.mode == EnemyState.WANDER and enemy.seen is None
    game.power_up()
    game.distances = game.maze.distances(game.player.cell)
    game.detect(enemy)
    assert enemy.mode == EnemyState.FRIGHTENED
    assert game.distances[game.enemy_step(enemy)] > game.distances[(3, 4)]


def test_rendered_vision() -> None:
    """Check colors, occlusion and suppression against the real sight test."""
    from dataclasses import replace

    import pygame

    from app.vision import PATROL, PURSUIT, draw_vision
    from core.engine import ActorView

    game = Engine(Config(), FixtureMaze())
    maze = board(True)
    layer = pygame.Surface((700, 420), pygame.SRCALPHA)
    for state, ink in ((EnemyState.CHASE, PURSUIT),
                       (EnemyState.WANDER, PATROL),
                       (EnemyState.FRIGHTENED, None),
                       (EnemyState.RESPAWNING, None)):
        actor = ActorView(3, 2, Direction.RIGHT, state)
        view = replace(game.snapshot(), maze=maze, enemies=(actor,))
        layer.fill((0, 0, 0, 0))
        draw_vision(layer, view, game.config, 0, 0, 100, 60)
        if ink is None:
            assert not layer.get_bounding_rect()
            continue
        for r, c in [(3, 3), (3, 4), (3, 5), (2, 4), (4, 4), (2, 2),
                     (4, 3), (3, 1), (3.2, 4.5), (2.1, 3.2)]:
            pixel = layer.get_at((round(100*c+50), round(60*r+30)))
            if visible(maze, (3, 2), actor.direction, (r, c), game.config):
                assert tuple(pixel) == ink
            else:
                assert pixel.a == 0
