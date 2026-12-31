"""Verify keyboard review controls through the application and engine."""
from collections.abc import Iterator
from pathlib import Path

import pygame
import pytest

from app.application import Application, OPTIONS, Page
from app.graphics import HEIGHT, WIDTH, Text
from app.moss_court import FOOTER_HEIGHT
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
    assert app.level_pick == 1 and game.phase is Phase.PAUSE
    press(app, pygame.K_DOWN)
    assert app.level_pick == 2
    press(app, pygame.K_ESCAPE)
    assert app.level_pick is None and game.phase is Phase.PLAY
    assert game.level == 1
    press(app, pygame.K_9)
    press(app, pygame.K_DOWN)
    press(app, pygame.K_RETURN)
    assert game.level == 2 and game.phase is Phase.PLAY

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
    assert not game.cheat_enabled and fresh.level_pick is None
    assert game.phase is Phase.PLAY and not game.assisted
    fresh.page = Page.MENU
    fresh.selected = OPTIONS.index("Settings")
    press(fresh, pygame.K_RETURN)
    press(fresh, pygame.K_DOWN)
    press(fresh, pygame.K_RETURN)
    assert Application(app.config, print).cheat_key == pygame.K_F3


@pytest.mark.parametrize("size", [(960, 600), (1360, 768), (1920, 1080)])
def test_cheat_bar_stays_outside_maze(
    app: Application, monkeypatch: pytest.MonkeyPatch, size: tuple[int, int],
) -> None:
    """Render every label and feedback within the reserved footer."""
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
    labels = [value for value, (_, y, _) in draws.items()
              if y == size[1]-32]
    assert [value[0] for value in labels[:-1]] == list("0123456789")
    assert labels[-1] == "F12 Hide"
    assert draws["1 Invincible ON"][2] == "mint"
    assert draws["3 Freeze Foes OFF"][2] == "muted"
    assert draws["4 +Life"][2] == "gold"
    assert "Extra life added" in draws
    for value in labels:
        x, y, _ = draws[value]
        assert x + app.screens.text.width(value, 14) < size[0]
        assert y-2 >= size[1]-FOOTER_HEIGHT

    press(app, pygame.K_F12)
    draws.clear()
    app.draw_game(surface)
    assert "F12 Hide" not in draws and "4 +Life" not in draws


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
