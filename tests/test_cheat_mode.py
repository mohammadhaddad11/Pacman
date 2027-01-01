"""Verify keyboard review controls through the application and engine."""
from collections.abc import Iterator
from pathlib import Path

import pygame
import pytest

from app.application import Application, OPTIONS, Page
from app.graphics import HEIGHT, WIDTH, Text
from app.moss_court import FOOTER_HEIGHT, HUD_HEIGHT
from core.config import Config
from core.engine import STEP, Engine, Motion, Phase
from core.maze import Direction


def press(app: Application, key: int, repeats: int = 3) -> None:
    """Dispatch one press, optional repeats, and its release."""
    for _ in range(repeats + 1):
        app.keydown(key)
    app.keyup(key)


def start(app: Application) -> Engine:
    """Start a game using the installed subject maze generator."""
    pytest.importorskip("mazegenerator")
    app.selected = OPTIONS.index("Classic Mode")
    press(app, pygame.K_RETURN)
    assert app.engine is not None, app.message
    return app.engine


@pytest.fixture
def app(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> Iterator[Application]:
    """Use transient preferences and an isolated score file."""
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.delenv("RELIC_VISUAL_PREVIEW", raising=False)
    pygame.display.quit()
    try:
        yield Application(Config(highscore_filename=tmp_path / "scores.json"),
                          print)
    finally:
        pygame.display.quit()


def test_controls_gate_repeat_restore_and_score(app: Application) -> None:
    """Exercise every binding, including transitions and highscore denial."""
    game = start(app)
    lives = game.lives
    for key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5,
                pygame.K_6, pygame.K_7, pygame.K_8, pygame.K_9, pygame.K_0):
        press(app, key)
    assert game.level == 0 and game.lives == lives and not game.assisted

    press(app, pygame.K_F3)
    assert game.cheat_enabled and not game.assisted
    press(app, pygame.K_1)
    press(app, pygame.K_3)
    press(app, pygame.K_KP4)
    press(app, pygame.K_5)
    press(app, pygame.K_6)
    press(app, pygame.K_7)
    assert game.assisted and game.lives == lives + 1
    assert game.safe and game.freeze and game.fast and game.powered
    assert game.frozen_remaining is not None

    press(app, pygame.K_2)
    assert game.level == 1 and game.lives == lives + 1
    assert game.safe and game.fast and game.freeze and not game.powered
    maze = game.maze
    before_gums = set(game.gums)
    game.gums.pop()
    game.started = True
    game.update()
    press(app, pygame.K_8)
    assert game.maze is maze and game.gums == before_gums
    assert game.time == 0 and not game.started

    press(app, pygame.K_9)
    assert app.level_pick and game.phase is Phase.PLAY
    press(app, pygame.K_DOWN)
    assert app.level_pick and game.desired is Direction.DOWN
    game.update()
    assert game.time > 0
    press(app, pygame.K_ESCAPE)
    assert not app.level_pick and game.phase is Phase.PLAY
    assert game.level == 1
    press(app, pygame.K_9)
    press(app, pygame.K_3)
    assert game.level == 2 and game.phase is Phase.PLAY
    press(app, pygame.K_ESCAPE)

    press(app, pygame.K_6)
    press(app, pygame.K_0)
    assert game.cheat_enabled and game.assisted
    assert not any((game.safe, game.freeze, game.fast, game.powered))
    assert game.frozen_remaining is None
    for key in (pygame.K_1, pygame.K_3, pygame.K_5, pygame.K_6, pygame.K_7):
        press(app, key)
    press(app, pygame.K_F3)
    assert not game.cheat_enabled and game.assisted
    assert not any((game.safe, game.freeze, game.fast, game.powered))
    assert game.frozen_remaining is None
    press(app, pygame.K_4)
    assert game.lives == lives + 1

    game.phase = Phase.WIN
    app.name = "Reviewer"
    press(app, pygame.K_RETURN)
    assert app.page is Page.MENU
    assert app.scores.read() == [] and not app.scores.path.exists()


def test_frozen_timer_movement_and_earned_power(app: Application) -> None:
    """Check double speed, timer freeze and naturally earned power."""
    game = start(app)
    press(app, pygame.K_F3)
    center = game.maze.center
    direction = next(d for d in Direction
                     if game.maze.step(center, d) != center)
    game.direction(direction)
    game.move_player(STEP)
    normal_progress = game.player.progress
    game.player = Motion(game.maze.center)
    press(app, pygame.K_5)
    game.move_player(STEP)
    assert game.player.progress == pytest.approx(2*normal_progress)

    press(app, pygame.K_3)
    press(app, pygame.K_7)
    remaining = game.snapshot().remaining
    positions = tuple(e.body.position for e in game.enemies)
    game.update()
    assert game.snapshot().remaining == remaining
    assert tuple(e.body.position for e in game.enemies) == positions
    game.power_up()
    earned = game.power_until
    game.update()
    press(app, pygame.K_6)
    assert game.power_until > earned
    press(app, pygame.K_F3)
    assert game.power_until == earned and game.powered
    game.update()
    assert game.snapshot().remaining == pytest.approx(remaining - STEP)
    assert tuple(e.body.position for e in game.enemies) != positions


def test_settings_conflicts_persistence_and_restore(app: Application) -> None:
    """Save a free activation key, load the next session and restore F3."""
    app.selected = OPTIONS.index("Settings")
    press(app, pygame.K_RETURN)
    press(app, pygame.K_RETURN)
    for key in (pygame.K_w, pygame.K_LEFT, pygame.K_p, pygame.K_F11,
                pygame.K_F5, pygame.K_F8, pygame.K_4, pygame.K_KP4,
                pygame.K_RETURN):
        press(app, key)
        assert app.binding_capture and app.cheat_key == pygame.K_F3
        assert "already used" in app.binding_message
    press(app, pygame.K_F4)
    assert not app.binding_capture and app.key_path.is_file()

    fresh = Application(app.config, print)
    assert fresh.cheat_key == pygame.K_F4
    game = start(fresh)
    press(fresh, pygame.K_F3)
    assert not game.cheat_enabled
    press(fresh, pygame.K_F4)
    assert game.cheat_enabled
    press(fresh, pygame.K_9)
    press(fresh, pygame.K_F4)
    assert not game.cheat_enabled and not fresh.level_pick
    assert game.phase is Phase.PLAY and not game.assisted
    fresh.page = Page.MENU
    fresh.selected = OPTIONS.index("Settings")
    press(fresh, pygame.K_RETURN)
    press(fresh, pygame.K_DOWN)
    press(fresh, pygame.K_RETURN)
    assert Application(app.config, print).cheat_key == pygame.K_F3


@pytest.mark.parametrize("size", [(960, 600), (1360, 768), (1920, 1080)])
def test_cheat_indicator_stays_outside_maze(
    app: Application, monkeypatch: pytest.MonkeyPatch, size: tuple[int, int],
) -> None:
    """Check all ten shortcuts, feedback and charge outside the maze."""
    game = start(app)
    surface = pygame.Surface(size)
    app.apply_binding(pygame.K_F12)
    app.draw_game(surface)
    board = app.moss_court
    ground = board.ground
    before = (board.bounds, board.size, board.point(0, 0))
    assert board.bounds[1] + FOOTER_HEIGHT < size[1]

    draws: dict[str, tuple[int, int, str]] = {}
    put = Text.put

    def record(self: Text, dest: pygame.Surface, value: str, x: int, y: int,
               font: int = 17, ink: str = "ivory", tracking: int = 0) -> None:
        """Record visible glyph positions while still painting the frame."""
        draws[value] = x, y, ink
        put(self, dest, value, x, y, font, ink, tracking)

    monkeypatch.setattr(Text, "put", record)
    press(app, pygame.K_F12)
    press(app, pygame.K_1)
    press(app, pygame.K_4)
    press(app, pygame.K_LEFT)
    game.update()
    assert game.phase is Phase.PLAY and game.time > 0
    app.draw_game(surface)

    assert (board.bounds, board.size, board.point(0, 0)) == before
    assert board.ground is ground
    assert draws["F12 Cheats"][2] == "gold"
    assert "Extra life added" in draws and "LV 01" in draws
    assert draws["Extra life added"][2] == "mint"
    assert draws["Invincible"][2] == draws["+Life"][2] == "gold"
    labels = [v for v, (_, y, _) in draws.items() if y == size[1]-54]
    keys = [v for v, (_, y, _) in draws.items() if y == size[1]-79]
    keys.sort(key=lambda key: draws[key][0])
    assert keys == [*"0123456789", "TAB"]
    assert len(labels) == 11 and "Vision" in labels
    positions = [draws[k][0]+(5 if k == "TAB" else 0) for k in keys]
    assert len({b-a for a, b in zip(positions, positions[1:])}) == 1
    for number, x in zip(keys, positions):
        color = surface.get_at((x+21, size[1]-32))[:3]
        assert (color == (225, 180, 95)) == (number == "1")
    assert draws["1"][2] == "gold" and draws["4"][2] == "muted"
    for value in labels:
        x, y, _ = draws[value]
        assert 0 <= x < x + app.screens.text.width(value, 14) <= size[0]
        assert y+16 < size[1]-20

    press(app, pygame.K_6)
    draws.clear()
    app.draw_game(surface)
    assert draws["8.0s"][1]+16 <= HUD_HEIGHT
    assert draws["Power"][2] == "gold" and draws["6"][2] == "gold"
    press(app, pygame.K_F12)
    draws.clear()
    app.draw_game(surface)
    assert "F12 Cheats" not in draws and "8.0s" not in draws


@pytest.mark.parametrize("width", [960, 1360, 1920])
def test_level_prompt(app: Application, monkeypatch: pytest.MonkeyPatch,
                      width: int) -> None:
    """Explain the special zero mapping to the right of Levels."""
    screen = pygame.Surface((width, 600))
    draws: dict[str, tuple[int, int, str]] = {}

    def record(dest: pygame.Surface, value: str, x: int, y: int,
               size: int, ink: str = "ivory") -> None:
        """Record shortcut and prompt captions."""
        draws[value] = x, y, ink

    monkeypatch.setattr(app.screens.hud, "put", record)
    app.screens.cheat_strip(screen, "F3", {}, 9, True)
    assert draws["Reset"][0] < draws["Invincible"][0] < draws["Levels"][0]
    assert draws["Levels"][0]+50 < draws["Pick level 1-9"][0]
    assert draws["= Level 10"][0]+70 < width


def test_direct_level_keys(app: Application) -> None:
    """Use both digit rows without repeating 9 or running another cheat."""
    game = start(app)
    press(app, pygame.K_F3)
    press(app, pygame.K_1)
    press(app, pygame.K_9, repeats=6)
    assert game.level == 0 and app.level_pick
    for digit in (2, 3, 6, 1, 4, 5, 7, 8, 9, 0):
        assert app.level_pick and game.phase is Phase.PLAY
        name = f"K_KP{digit}" if digit % 2 == 0 else f"K_{digit}"
        key = getattr(pygame, name)
        press(app, key)
        assert game.level == (digit or 10)-1 and app.level_pick
        assert game.safe and not game.fast and not game.freeze
        assert not game.powered and game.frozen_remaining is None
        assert game.lives == 3 and game.assisted
    press(app, pygame.K_KP9)
    press(app, pygame.K_0)
    assert game.level == 9 and game.safe
    press(app, pygame.K_ESCAPE)
    assert not app.level_pick and game.phase is Phase.PLAY
    press(app, pygame.K_0)
    assert not game.safe


def test_panel_idle_and_wake(app: Application,
                             monkeypatch: pytest.MonkeyPatch) -> None:
    """Only a fresh digit raises the panel and triggers one action."""
    game = start(app)
    now = 10.0
    monkeypatch.setattr("app.application.perf_counter", lambda: now)
    press(app, app.cheat_key)
    now += 4.9
    press(app, pygame.K_RIGHT)
    assert app.panel_offset(now) == 0
    now += .25
    midway = app.panel_offset(now)
    assert 0 < midway < 54
    press(app, pygame.K_1)
    assert game.safe and app.panel_offset(now) == midway
    now += .25
    assert app.panel_offset(now) == 0
    now += 5.2
    assert app.panel_offset(now) == 54
    lives = game.lives
    press(app, pygame.K_KP4, repeats=5)
    assert game.lives == lives+1
    assert 0 < app.panel_offset(now+.1) < 54
    assert app.panel_offset(now+.21) == 0
    press(app, pygame.K_9)
    now += 6
    assert app.level_pick and app.panel_offset(now) == 54
    press(app, pygame.K_2)
    assert app.level_pick and game.level == 1
    now += 6
    press(app, app.cheat_key)
    press(app, app.cheat_key)
    assert not app.level_pick and app.panel_offset(now) == 0


def test_toast_lifetime(app: Application, monkeypatch: pytest.MonkeyPatch,
                        ) -> None:
    """Replace the last notice and fade without touching the HUD or maze."""
    game = start(app)
    surface = pygame.Surface((1920, 1080))
    now = 10.0
    monkeypatch.setattr("app.application.perf_counter", lambda: now)
    press(app, pygame.K_RIGHT)
    game.update()
    press(app, app.cheat_key)
    press(app, pygame.K_5)
    assert app.cheat_message == "Double speed on"
    now += 1
    press(app, pygame.K_5)
    assert app.cheat_message == "Double speed off"
    assert app.cheat_message_until == 13.0
    app.draw_game(surface)
    active = surface.copy()
    now = 12.8
    app.draw_game(surface)
    fading = surface.copy()
    now = 13.0
    app.draw_game(surface)
    diff = pygame.Surface(surface.get_size())
    diff.blit(active, (0, 0))
    diff.blit(surface, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
    diff.set_colorkey((0, 0, 0))
    rect = diff.get_bounding_rect()
    assert rect.width > 0 and rect.bottom <= 1080-92
    assert rect.top >= app.moss_court.floor_bottom(surface, game.maze)
    frames = [pygame.image.tobytes(frame.subsurface(rect), "RGB")
              for frame in (active, fading, surface)]
    assert len(set(frames)) == 3


def test_hidden_panel_restores_scene(app: Application) -> None:
    """Compare every panel pixel before, during and after a toggle."""
    game = start(app)
    surface = pygame.Surface((1360, 768))
    press(app, pygame.K_RIGHT)
    game.update()
    panel = surface.subsurface((220, 676, 920, 72))
    app.draw_game(surface)
    original = pygame.image.tobytes(panel, "RGB")
    press(app, app.cheat_key)
    app.draw_game(surface)
    assert pygame.image.tobytes(panel, "RGB") != original
    press(app, app.cheat_key)
    app.draw_game(surface)
    assert pygame.image.tobytes(panel, "RGB") == original
    for size in (14, 17, 21, 27):
        assert len({app.screens.hud.width(str(i), size)
                    for i in range(10)}) == 1


def test_fullscreen_default_and_window_toggle(
    app: Application, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Enter fullscreen at launch and retain it across game screens."""
    desktop = (1360, 768)
    modes: list[tuple[tuple[int, int], int]] = []

    def set_mode(size: tuple[int, int], flags: int = 0) -> pygame.Surface:
        """Record mode requests and supply the corresponding framebuffer."""
        modes.append((size, flags))
        return pygame.Surface(size)

    monkeypatch.setattr(pygame.display, "get_desktop_sizes", lambda: [desktop])
    monkeypatch.setattr(pygame.display, "set_mode", set_mode)
    fresh = Application(app.config, print)
    assert fresh.fullscreen and modes[-1] == (desktop, pygame.FULLSCREEN)
    game = start(fresh)
    fresh.draw()
    assert fresh.fullscreen and fresh.moss_court.bounds[0] == desktop[0]

    press(fresh, pygame.K_F11)
    assert not fresh.fullscreen and modes[-1][1] == pygame.RESIZABLE
    size = fresh.screen.get_size()
    press(fresh, pygame.K_F11)
    assert fresh.fullscreen and modes[-1] == (desktop, pygame.FULLSCREEN)
    press(fresh, pygame.K_F11)
    assert fresh.screen.get_size() == size
    press(fresh, pygame.K_F11)
    press(fresh, pygame.K_F3)
    press(fresh, pygame.K_2)
    fresh.draw()
    assert fresh.fullscreen and game.level == 1
    assert fresh.screen.get_size() == desktop
    assert fresh.fixed_canvas.get_size() == (WIDTH, HEIGHT)


def test_vision_toggle(app: Application) -> None:
    """Vision needs cheat access, ignores repeats and clears on exit."""
    game = start(app)
    court = app.moss_court
    press(app, pygame.K_TAB)
    assert court.sight_config is None and not game.assisted
    press(app, pygame.K_F3)
    press(app, pygame.K_TAB)
    assert court.sight_config == game.config and game.assisted
    assert app.cheat_message == "Vision on"
    app.draw()
    press(app, pygame.K_TAB)
    assert court.sight_config is None and app.cheat_message == "Vision off"
    press(app, pygame.K_TAB)
    press(app, pygame.K_F3)
    assert court.sight_config is None and not game.cheat_enabled
    assert game.assisted
