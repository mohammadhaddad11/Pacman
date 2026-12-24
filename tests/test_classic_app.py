"""Exercise Classic screens and keyboard routing with a real SDL surface."""
from collections.abc import Generator
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter

import pygame
import pytest

from app.application import Application, MOVE, OPTIONS, Page
from app.highscores import Score
from classic.renderer import ClassicRenderer
from core.config import Config
from core.engine import Phase
from core.maze import MazeError

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def app(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> Generator[Application, None, None]:
    """Create isolated ranked scores and default to the dummy video driver."""
    if "SDL_VIDEODRIVER" not in os.environ:
        monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    notes: list[str] = []
    try:
        yield Application(Config(highscore_filename=tmp_path / "scores.json"),
                          notes.append)
    finally:
        pygame.display.quit()


def start_classic(app: Application) -> None:
    """Select Classic using the main menu and the assigned package."""
    pytest.importorskip("mazegenerator")
    app.selected = OPTIONS.index("Classic Mode")
    app.key(pygame.K_RETURN)
    assert app.page is Page.GAME and app.engine is not None, app.message
    assert isinstance(app.renderer, ClassicRenderer)


@pytest.mark.parametrize("win", [True, False])
def test_result_screens_save_scores_and_return_to_main(
    app: Application, win: bool,
) -> None:
    """Drive conditions for each result and submit through the screen."""
    start_classic(app)
    game = app.engine
    assert game is not None
    game.started = True
    if win:
        game.level = len(game.config.levels) - 1
        game.gums = {game.player.cell}
    else:
        game.deadline = 0
        game.lives = 1
    game.update()
    assert game.phase is (Phase.WIN if win else Phase.LOSS)
    app.draw()
    app.key(pygame.K_RETURN)
    assert app.message and app.page is Page.GAME
    for char in "Courier 42!additional":
        app.key(pygame.K_a, char)
    assert app.name == "Courier 42"
    app.key(pygame.K_BACKSPACE)
    assert app.name == "Courier 4"
    app.key(pygame.K_2, "2")
    app.draw()
    app.key(pygame.K_RETURN)
    assert app.page is Page.MENU
    assert app.scores.read() == [Score("Courier 42", game.score, "Classic")]
    app.selected = OPTIONS.index("Highscores")
    app.key(pygame.K_RETURN)
    assert app.page is Page.SCORES
    app.draw()
    app.key(pygame.K_ESCAPE)
    assert app.page is Page.MENU


def test_menu_help_pause_and_resume(app: Application) -> None:
    """Navigate instructions, then resume and abandon a paused game."""
    app.draw()
    app.key(pygame.K_UP)
    app.key(pygame.K_UP)
    app.key(pygame.K_RETURN)
    assert app.page is Page.HELP
    app.draw()
    app.key(pygame.K_ESCAPE)
    start_classic(app)
    game = app.engine
    assert game is not None
    app.draw()
    app.key(pygame.K_p)
    assert game.phase is Phase.PAUSE
    app.draw()
    app.key(pygame.K_RETURN)
    assert game.phase is Phase.PLAY
    app.key(pygame.K_ESCAPE)
    app.key(pygame.K_DOWN)
    app.key(pygame.K_RETURN)
    assert app.page is Page.MENU
    app.selected = OPTIONS.index("Exit")
    app.key(pygame.K_RETURN)
    assert not app.running


def test_assigned_package_error_returns_to_menu(
    app: Application, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Present a load failure inside the application and allow navigation."""
    def missing() -> None:
        raise MazeError("Install the assigned test wheel.")

    monkeypatch.setattr("app.application.ExternalMaze", missing)
    app.key(pygame.K_RETURN)
    assert app.page is Page.ERROR and "test wheel" in app.message
    app.draw()
    app.key(pygame.K_ESCAPE)
    assert app.page is Page.MENU


def test_review_run_skips_ranked_scores(app: Application) -> None:
    """Finish an assisted campaign without writing to the ranked file."""
    start_classic(app)
    game = app.engine
    assert game is not None
    game.assisted = True
    game.phase = Phase.WIN
    app.draw()
    app.key(pygame.K_RETURN)
    assert app.page is Page.MENU and not app.scores.path.exists()


def test_live_event_loop(
    app: Application, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Route real SDL events from the menu through play and clean shutdown."""
    pytest.importorskip("mazegenerator")
    real_draw = app.draw
    deadline = perf_counter() + 5
    stage = 0

    def post(key: int) -> None:
        pygame.event.post(pygame.event.Event(
            pygame.KEYDOWN, key=key, unicode="",
        ))

    def drive_window() -> None:
        nonlocal stage
        assert perf_counter() < deadline
        assert app.page is not Page.ERROR, app.message
        real_draw()
        game = app.engine
        if stage == 0:
            post(pygame.K_RETURN)
            stage = 1
        elif stage == 1 and game is not None:
            key = next(
                key for key, direction in MOVE.items()
                if game.maze.step(game.maze.center, direction)
                != game.maze.center
            )
            post(key)
            stage = 2
        elif stage == 2 and game is not None and game.score >= 10:
            assert game.player.position != game.maze.center
            post(pygame.K_ESCAPE)
            stage = 3
        elif stage == 3 and game is not None and game.phase is Phase.PAUSE:
            pygame.event.post(pygame.event.Event(pygame.QUIT))
            stage = 4

    monkeypatch.setattr(app, "draw", drive_window)
    app.run()
    assert stage == 4 and not app.running


def test_classic_start_with_adventure_unavailable(tmp_path: Path) -> None:
    """Build and draw Classic with every Adventure import blocked."""
    pytest.importorskip("mazegenerator")
    script = """
import builtins
from pathlib import Path
import sys

sys.path.insert(0, sys.argv[1])
original_import = builtins.__import__
def constrained(name, *args, **kwargs):
    if name.partition('.')[0] == 'adventure':
        raise ImportError('Adventure intentionally absent')
    return original_import(name, *args, **kwargs)
builtins.__import__ = constrained

import pygame
from app.application import Application, Page
from core.config import Config

game = Application(Config(highscore_filename=Path('scores.json')), print)
game.key(pygame.K_RETURN)
assert game.page is Page.GAME, game.message
assert game.mode == 'Classic'
game.draw()
pygame.display.flip()
pygame.display.quit()
"""
    result = subprocess.run(
        [sys.executable, "-I", "-c", script, str(ROOT)],
        cwd=tmp_path, env={**os.environ, "SDL_VIDEODRIVER": "dummy"},
        capture_output=True, text=True, timeout=15,
    )
    assert result.returncode == 0, result.stdout + result.stderr
