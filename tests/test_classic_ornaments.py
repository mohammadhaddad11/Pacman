"""Check ornament coverage, registration and reuse on live wall geometry."""
from random import Random

import pygame
import pytest

from app.classic_themes import campaign
from app.sunveil.ornaments import face, relief
from app.sunveil.temple import TempleCourt
from core.config import Config, Level
from core.engine import Engine
from core.maze_adapter import ExternalMaze


def test_classic_reliefs(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep every changed pixel inside the top of an opaque live stone."""
    pytest.importorskip("mazegenerator")
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    pygame.display.quit()
    pygame.display.init()
    pygame.display.set_mode((960, 600))
    try:
        themes = campaign()
        levels = tuple(Level(*theme["scene"]["grid"]) for theme in themes)
        game = Engine(Config(levels=levels), ExternalMaze(), rng=Random(91))
        court = TempleCourt()
        for theme in themes:
            view = game.snapshot()
            court.draw(pygame.Surface((1920, 1080)), view)
            assert court.hd
            style = theme["ornaments"]
            count = sum(k.startswith("wall_stone_")
                        for _, k, _, _ in court.scenery)
            quota = round(count * .05)
            assert len(court.decorated) == 2 * quota
            names = list(court.ornaments.values())
            assert names.count(style["crest"]) == quota
            for (key, x, y), variant in court.decorated.items():
                assert (x, y) in court.ornaments
                plain = court.interior.subsurface(court.rects[key][:4])
                box = face(court, key, style["face_height"])
                assert box and plain.get_size() == variant.get_size()
                safe = box.inflate(-2, -2)
                changed = [(i, j) for i in range(plain.get_width())
                           for j in range(plain.get_height())
                           if plain.get_at((i, j)) != variant.get_at((i, j))]
                assert changed
                assert all(safe.collidepoint(p) and plain.get_at(p).a > 245
                           for p in changed)
            misses = relief.cache_info().misses
            court.draw(pygame.Surface((960, 600)), view)
            assert relief.cache_info().misses == misses
            assert view == game.snapshot()
            game.next_level()
        custom = Engine(Config(), ExternalMaze())
        court.draw(pygame.Surface((960, 600)), custom.snapshot())
        assert not court.hd and court.decorated
    finally:
        pygame.display.quit()
