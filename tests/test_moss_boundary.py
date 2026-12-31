"""Validate Moss Court perimeter placement without altering maze topology."""
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pygame
import pytest

import app.application as application
from app.moss_boundary import BACKGROUND, edge_side
from app.moss_court import MossCourt
from core.config import Config, Level
from core.engine import Engine
from core.maze import Direction
from core.maze_adapter import ExternalMaze


def test_boundary_can_follow_generated_edges(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Check every side, corner, and one gate at the requested dimensions."""
    pytest.importorskip("mazegenerator")
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    pygame.display.quit()
    pygame.display.init()
    pygame.display.set_mode((1100, 740))
    try:
        renderer = MossCourt()
        renderer.apply_visuals(replace(renderer.settings, enabled=False))
        for cols, rows in ((11, 7), (17, 10)):
            game = Engine(Config(levels=(Level(cols, rows),)*10, seed=42),
                          ExternalMaze())
            maze = game.maze
            state = game.snapshot()
            closed = {side: [edge for edge in maze.edges
                             if edge_side(edge, maze) == side]
                      for side in ("north", "east", "south", "west")}
            for resolution in ((1100, 740), (1360, 768), (1920, 1080)):
                renderer.draw(pygame.Surface(resolution), state)
                gate = [entry for entry in renderer.scenery
                        if entry[1].startswith("boundary_gate")]
                assert len(gate) == 1
                assert gate[0][2] == renderer.point(0, cols/2)[0]
                assert not any(e[1] == "arch" for e in renderer.scenery)
                posts = {(x, y) for _, k, x, y in renderer.scenery
                         if k in {"boundary_NW", "boundary_NE",
                                  "boundary_SW", "boundary_SE"}}
                assert posts == {renderer.point(r, c) for r, c in
                                 ((0, 0), (0, cols), (rows, 0), (rows, cols))}
                for side, edges in closed.items():
                    prefix = "boundary_"+side
                    modules = [(x, y) for _, key, x, y in renderer.scenery
                               if key.startswith(prefix)]
                    expected = [renderer.point(*start) for start, _ in edges]
                    assert Counter(modules) == Counter(expected)
                landmarks = Counter(entry[1] for entry in renderer.scenery)
                for name, count in (("banner", 2), ("torch", 4),
                                    ("smallFall", 2), ("pool", 2),
                                    ("largeWest", 1), ("largeEast", 1),
                                    ("mourner", 1), ("orb", 1), ("stairs", 1),
                                    ("southA", 1), ("southB", 1)):
                    assert landmarks["boundary_"+name] == count
                centers = [renderer.point(r+.5, c+.5) for r, c in maze.cells]
                for _, key, x, y in renderer.scenery:
                    _, _, width, height, ax, ay = renderer.rects[key]
                    assert 0 <= x-ax <= renderer.bounds[0]-width
                    assert 0 <= y-ay <= renderer.bounds[1]-height
                    if key.startswith("boundary_"):
                        bounds = pygame.Rect(x-ax, y-ay, width, height)
                        assert not any(bounds.collidepoint(p) for p in centers)

                for r, c in maze.cells:
                    for d in Direction:
                        if d.from_cell((r, c)) not in maze.cells and (
                            d.from_cell((r, c))[0] not in range(rows)
                            or d.from_cell((r, c))[1] not in range(cols)
                        ):
                            assert maze.step((r, c), d) == (r, c)
                assert game.snapshot() == state
    finally:
        pygame.display.quit()


def test_f5_reversible_entrance_and_background(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Reload the facade without moving the gate center or resetting play."""
    pytest.importorskip("mazegenerator")
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.delenv("RELIC_VISUAL_PREVIEW", raising=False)
    pygame.display.quit()
    try:
        assert BACKGROUND.is_file()
        app = application.Application(Config(
            levels=(Level(11, 7),)*10,
            highscore_filename=tmp_path/"scores.json",
        ), print)
        # Exercise the responsive Moss Court renderer outside TempleCourt.
        app.moss_court = MossCourt()
        app.visual_dev = True
        app.start(False)
        assert app.engine is not None, app.message
        app.key(pygame.K_RIGHT)
        app.engine.update()
        state = app.engine.snapshot()
        renderer = app.moss_court
        original = renderer.settings
        canvas = pygame.Surface((1100, 740))
        app.draw_game(canvas)
        point = renderer.point(0, state.maze.width/2)
        frame = renderer.size, renderer.bounds
        classic = replace(original, boundary=replace(original.boundary,
                                                     enabled=False))
        monkeypatch.setattr(application, "read", lambda: classic)
        app.key(pygame.K_F5)
        app.draw_game(canvas)
        assert [e[2] for e in renderer.scenery if e[1] == "arch"] == [point[0]]
        assert not any(e[1].startswith("boundary_") for e in renderer.scenery)
        monkeypatch.setattr(application, "read", lambda: original)
        app.key(pygame.K_F5)
        app.draw_game(canvas)
        assert [e[2] for e in renderer.scenery
                if e[1].startswith("boundary_gate")] == [point[0]]
        assert (renderer.size, renderer.bounds) == frame
        assert app.engine.snapshot() == state
    finally:
        pygame.display.quit()
