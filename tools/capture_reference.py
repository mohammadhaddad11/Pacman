"""Capture the playable reference dungeon from a native SDL window."""
from pathlib import Path
import sys

import pygame

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.application import Application, Page  # noqa: E402
from core.config import load  # noqa: E402
from core.engine import Phase  # noqa: E402


def capture() -> None:
    """Move the courier and save a full-resolution gameplay frame."""
    out = ROOT / "artifacts/screenshots" / "reference"
    out.mkdir(parents=True, exist_ok=True)
    config = load(ROOT/"visual-reference.json", print)
    app = Application(config, print)
    try:
        app.key(pygame.K_RETURN)
        game = app.engine
        assert game is not None and app.page is Page.GAME, app.message
        app.key(pygame.K_RIGHT)
        for _ in range(42):
            game.update()
        assert game.score >= 20 and game.phase is Phase.PLAY
        assert game.player.position != game.maze.center
        app.draw()
        pygame.display.flip()
        pygame.image.save(app.screen, str(out/"elevated-top-down.png"))
        print(app.mode, pygame.display.get_driver(),
              app.renderer.roster(game.level+1), game.score)
    finally:
        pygame.display.quit()


if __name__ == "__main__":
    capture()
