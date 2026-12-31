"""Verify that the approval scene is shared and its artwork resolves."""
from pathlib import Path

import pygame
import pytest

from app.application import Application, Page
from app.board import Viewport
from app.projection import project
from core.config import load
from core.engine import Engine
from core.maze_adapter import FixtureMaze

ROOT = Path(__file__).resolve().parents[1]


def test_reference_rosters_and_player_states(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Render seven supplied types across two runs with four actors each."""
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    config = load(ROOT/"visual-reference.json", lambda _: None)
    app = Application(config, lambda _: None)
    try:
        assert config.maze_source == "fixture"
        assert not (config.enable_traps or config.enable_enemy_abilities)
        all_types: set[str] = set()
        for option in (0, 1):
            app.selected = option
            app.key(pygame.K_RETURN)
            game = app.engine
            assert app.page is Page.GAME and game is not None
            assert not game.encounters or all(
                not (getattr(e, "abilities") or getattr(e, "traps"))
                for e in game.encounters
            )
            normal = game.snapshot()
            assert len(normal.enemies) == 4
            assert normal.maze == FixtureMaze().make(config.levels[0], None)
            assert app.renderer.actor_key(normal, normal.player, 4) == (
                "player2"
            )
            if option:
                app.key(pygame.K_2)
                app.key(pygame.K_6)
                powered = game.snapshot()
                assert powered.maze == normal.maze and powered.power > 0
                assert app.renderer.actor_key(powered, powered.player, 4) == (
                    "powered2"
                )
            all_types.update(app.renderer.roster(game.level+1))
            app.draw()
            app.key(pygame.K_ESCAPE)
            app.key(pygame.K_DOWN)
            app.key(pygame.K_RETURN)
        assert all_types == {"slime0", "slime1", "slime2", "slime3",
                             "brute", "beast", "guardian"}
    finally:
        pygame.display.quit()


def test_projection_uses_ground_positions_only() -> None:
    """Keep smooth movement and wall masks independent of visual scale."""
    config = load(ROOT/"visual-reference.json", lambda _: None)
    engine = Engine(config, FixtureMaze())
    maze = engine.maze
    v = Viewport.fit(maze, True)
    row, col = maze.center
    x, y = v.center(row, col)
    moved_x, moved_y = v.center(row, col+.5)
    assert moved_x > x and moved_y == y
    assert maze.masks == FixtureMaze().make(config.levels[0], None).masks


def test_frontal_ground_axes_are_unskewed() -> None:
    """Elevation affects only screen height; rows and columns stay true."""
    assert project(0, 1) == (1, 0)
    x, y = project(1, 0)
    assert x == 0 and y > 0
    assert project(1, 0, 1)[0] == x
    assert project(1, 0, 1)[1] < y
