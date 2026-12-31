"""Check the Classic pilot keeps the whole board in its available area."""
import json

import pygame
import pytest

from app.graphics import UI_ART
from app.moss_court import FOOTER_HEIGHT, HUD_HEIGHT, MossCourt, board_fit
from pathlib import Path

from core.config import Config, Level, load
from core.engine import Engine
from core.maze_adapter import ExternalMaze


def test_fit_for_every_configurable_dimension() -> None:
    """Reserve room for every corner along all configured maze dimensions."""
    sizes = list(map(int, json.loads((UI_ART/"moss.json").read_text())))
    from types import SimpleNamespace
    from typing import cast
    from core.maze import Maze

    resolutions = ((960, 600), (1100, 740), (1360, 768), (1920, 1080))
    for width, height in resolutions:
        h = height-HUD_HEIGHT-FOOTER_HEIGHT
        for cols in range(9, 28):
            for rows in range(7, 20):
                maze = cast(Maze, SimpleNamespace(width=cols, height=rows))
                s, row, x, y = board_fit(maze, (width, h), sizes)
                assert x >= s//2 and x+cols*s+s//2 <= width
                assert y >= round(.95*s) and y+rows*row+round(.33*s) <= h


def test_actual_atlas_fits_native_maze_sizes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify actual wall and scenery source rectangles fit the playfield."""
    pytest.importorskip("mazegenerator")
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    pygame.display.init()
    pygame.display.set_mode((960, 600))
    try:
        renderer = MossCourt()
        source = ExternalMaze()
        for cols, rows in ((11, 7), (17, 10), (27, 19)):
            engine = Engine(Config(levels=(Level(cols, rows),)*10), source)
            for size in ((1100, 740), (1360, 768), (1920, 1080)):
                snapshot = engine.snapshot()
                renderer.draw(pygame.Surface(size), snapshot)
                assert engine.snapshot() == snapshot
                w, h = renderer.bounds
                for row, col in snapshot.maze.corners:
                    x, y = renderer.point(row+.5, col+.5)
                    for _, _, aw, ah, ax, ay in renderer.actors.values():
                        assert 0 <= x-ax < x-ax+aw <= w
                        assert 0 <= y-ay < y-ay+ah <= h
                for _, name, x, y in renderer.scenery:
                    key = "fire0" if name == "fire" else name
                    _, _, sw, sh, ax, ay = renderer.rects[key]
                    assert 0 <= x-ax < x-ax+sw <= w
                    assert 0 <= y-ay < y-ay+sh <= h
    finally:
        pygame.display.quit()


def test_default_campaign_uses_assigned_progression() -> None:
    """Exercise the shipped dimensions with the assigned unchanged provider."""
    pytest.importorskip("mazegenerator")
    path = Path(__file__).resolve().parents[1] / "config.json"
    config = load(path, lambda _: None)
    expected = [(11, 7)]*2+[(13, 8)]*3+[(15, 9)]*3+[(17, 10)]*2
    source = ExternalMaze()
    assert [(level.width, level.height) for level in config.levels] == expected
    for number, level in enumerate(config.levels):
        maze = source.make(level, config.seed+number)
        assert (maze.width, maze.height) == expected[number]
        assert {maze.center, *maze.corners} <= maze.cells
