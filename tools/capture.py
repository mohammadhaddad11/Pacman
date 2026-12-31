"""Exercise the installed-wheel game and capture live display frames."""
from pathlib import Path
import os
import statistics
import sys
from time import perf_counter

import pygame

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application import Application, MOVE, Page  # noqa: E402
from core.config import load  # noqa: E402
from core.engine import STEP  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    """Drive game input and capture screenshots from the real renderer."""
    output = ROOT / "artifacts/screenshots"
    output.mkdir(exist_ok=True)
    config = load(ROOT / "config.json", lambda message: None)
    app = Application(config, print)
    print("Display:", pygame.display.get_driver())
    if os.environ.get("SDL_VIDEODRIVER") == "dummy":
        print("Using SDL dummy video.")

    def capture(name: str) -> None:
        app.draw()
        pygame.display.flip()
        pygame.image.save(app.screen, str(output / f"{name}.png"))

    capture("menu")
    for mode in (False, True):
        app.selected = int(mode)
        app.key(pygame.K_RETURN)
        engine = app.engine
        assert app.page is Page.GAME and engine is not None, app.message
        neighbors = engine.maze.neighbors(engine.maze.center)
        key = next(key for key, direction in MOVE.items()
                   if direction.from_cell(engine.maze.center) == neighbors[0])
        before = engine.player.position
        app.key(key)
        for _ in range(82):
            engine.update(STEP)
        assert engine.score > 0 and engine.player.position != before
        capture("adventure" if mode else "classic")
        elapsed = []
        for _ in range(120):
            start = perf_counter()
            app.draw()
            pygame.display.flip()
            elapsed.append(1000 * (perf_counter() - start))
        print(app.mode, "median render+flip ms", round(statistics.median(
            elapsed
        ), 2), "score", engine.score)
        app.key(pygame.K_ESCAPE)
        stopped = engine.time
        engine.update()
        assert stopped == engine.time
        if mode:
            capture("paused")
            app.key(pygame.K_ESCAPE)
            for level in range(2, 11):
                engine.next_level()
                capture(f"adventure-{level:02}")
        app.page = Page.MENU
    pygame.display.quit()


if __name__ == "__main__":
    main()
