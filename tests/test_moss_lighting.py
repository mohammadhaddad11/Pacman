"""Verify bounded lighting settings and live Moss Court cache invalidation."""
from dataclasses import replace
import json
from pathlib import Path

import pygame
import pytest

import app.application as application
from app.moss_court import MossCourt
from app.visual_settings import read
from core.config import Config, Level


def test_lighting_setting_bounds(tmp_path: Path) -> None:
    """Clamp extreme values and recover defaults for malformed fields."""
    path = tmp_path / "visual.json"
    path.write_text(json.dumps({"lighting": {
        "contact_shadows": {"enabled": False, "opacity": 4, "size": -2},
        "torch": {"color": [-20, 30, 400], "radius": 10,
                  "intensity": "high"},
        "ambient": {"brightness": .01},
        "gems": {"shadows": False, "glow_intensity": 100},
    }}), encoding="utf-8")
    values = read(path).lighting
    assert not values.contact_shadows and not values.gem_shadows
    assert (values.contact_opacity, values.contact_size) == (.8, .55)
    assert values.surfaces.torch_color == (0, 30, 255)
    assert values.surfaces.torch_radius == 2.5
    assert values.surfaces.torch_intensity == .32
    assert values.surfaces.brightness == .75 and values.gem_intensity == .25


def test_f5_lighting_preserves_game_and_reuses_static_cache(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exercise F5 while a Classic game is active and compare cache ids."""
    pytest.importorskip("mazegenerator")
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.delenv("RELIC_VISUAL_PREVIEW", raising=False)
    pygame.display.quit()
    try:
        config = Config(levels=(Level(11, 7),)*10, seed=42,
                        highscore_filename=tmp_path/"scores.json")
        app = application.Application(config, print)
        app.start(False)
        assert app.engine is not None, app.message
        # Exercise the responsive Moss Court renderer outside TempleCourt.
        app.moss_court = MossCourt()
        app.visual_dev = True
        app.key(pygame.K_LEFT)
        app.engine.update()
        game = app.engine.snapshot()
        canvas = pygame.Surface((1360, 768))
        court = app.moss_court
        app.draw_game(canvas)
        floor, initial_contacts = court.lit_floor, court.contacts
        raw = court.settings
        contact_off = replace(raw.lighting, contact_shadows=False)
        changed = replace(raw, lighting=contact_off)
        monkeypatch.setattr(application, "read", lambda: changed)
        app.key(pygame.K_F5)
        app.draw_game(canvas)
        assert court.contacts is not initial_contacts
        assert "player" not in court.contacts
        assert "gem_shadow" in court.contacts
        assert court.lit_floor is floor

        app.key(pygame.K_F8)
        app.draw_game(canvas)
        assert court.lit_floor is floor
        assert not court.settings.enabled

        changed = replace(court.settings, lighting=replace(
            changed.lighting, surfaces=replace(changed.lighting.surfaces,
                                               torches=False)))
        app.key(pygame.K_F5)
        app.draw_game(canvas)
        assert court.lit_floor is not floor
        assert app.engine.snapshot() == game
        assert court.light_key is not None
    finally:
        pygame.display.quit()
