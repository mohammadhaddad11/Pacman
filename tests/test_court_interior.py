"""Verify the full-HD interior uses the approved frame and live maze."""
from pathlib import Path

import pygame
import pytest

from app.hd_court import FullHDCourt
from core.config import load
from core.engine import Engine
from core.maze_adapter import ExternalMaze


def test_interior_preserves_surround_and_pickups(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Compare equal snapshots and bound the worst pickup overhang."""
    pytest.importorskip("mazegenerator")
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setattr("app.moss_court.monotonic", lambda: 10.)
    pygame.display.init()
    pygame.display.set_mode((1100, 740))
    try:
        game = Engine(load(Path("config.json"), lambda _: None),
                      ExternalMaze())
        state = game.snapshot()
        frames = []
        for choice in ("1", "0"):
            monkeypatch.setenv("RELIC_ORIGINAL_INTERIOR", choice)
            court = FullHDCourt()
            canvas = pygame.Surface((1920, 1080))
            court.draw(canvas, state)
            assert court.new_stone == (choice == "0")
            assert (court.size, court.height) == (124, 74)
            frames.append(canvas.copy())
        field = pygame.Rect(court.x, court.y+68, state.maze.width*court.size,
                            state.maze.height*court.height)
        assert pygame.image.tobytes(frames[0].subsurface(field), "RGB") != (
            pygame.image.tobytes(frames[1].subsurface(field), "RGB"))
        for frame in frames:
            frame.fill((0, 0, 0), field)
        assert pygame.image.tobytes(frames[0], "RGB") == pygame.image.tobytes(
            frames[1], "RGB")

        # At the lowest bob position, inspect the actual opaque pixels of
        # each pickup against the silhouettes of walls drawn in front of it.
        for r, c in state.gums | state.supers:
            key = "gem" if (r, c) in state.gums else "relic"
            sx, sy, w, h, ax, ay = court.rects[key]
            gem = court.atlas.subsurface((sx, sy, w, h))
            visible = pygame.mask.from_surface(gem)
            initial = visible.count()
            x, y = court.point(r+.5, c+.5)
            top = y-ay-(court.height//12-round(.031*court.size))
            for depth, name, wx, wy in court.scenery:
                if depth <= r+.5:
                    continue
                sx, sy, sw, sh, wax, way = court.rects[name]
                offset = wx-wax-(x-ax), wy-way-top
                if not pygame.Rect(*offset, sw, sh).colliderect((0, 0, w, h)):
                    continue
                part = court.scenery_atlas(name).subsurface((sx, sy, sw, sh))
                visible.erase(pygame.mask.from_surface(part), offset)
            assert visible.count() >= initial*.25, (r, c, visible.count())
        assert game.snapshot() == state
    finally:
        pygame.display.quit()
