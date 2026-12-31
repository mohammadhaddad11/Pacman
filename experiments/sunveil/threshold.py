"""Play or capture an isolated Sunveil review using the assigned provider."""
import argparse
from dataclasses import replace
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import pygame  # noqa: E402
from app.application import Application  # noqa: E402
from app.cheat_keys import MOVE  # noqa: E402
from app.sunveil.open_court import OpenCourt  # noqa: E402
from core.config import load  # noqa: E402
from core.engine import STEP  # noqa: E402
from app.sunveil.court import SunveilCourt  # noqa: E402

OUT = ROOT/'artifacts/screenshots'/'threshold'


def review(seed: int, capture: bool) -> None:
    """Use the live Classic game and save a comparable moving frame."""
    config = replace(load(ROOT/'config.json', lambda _: None), seed=seed)
    app = Application(config, print)
    settings = app.moss_court.settings
    app.moss_court = OpenCourt()
    app.moss_court.apply_visuals(settings)
    app.key(pygame.K_RETURN)
    assert app.mode == 'Classic' and app.engine is not None, app.message
    app.resizable = True
    app.fullscreen = False
    app.screen = pygame.display.set_mode((1920, 1080))
    if not capture:
        app.run()
        return
    game = app.engine
    key = next(k for k, direction in MOVE.items()
               if game.maze.step(game.player.cell, direction)
               != game.player.cell)
    app.key(key)
    for _ in range(90):
        game.update(STEP)
    snap = game.snapshot()
    assert snap.level == 1 and snap.started
    OUT.mkdir(exist_ok=True, parents=True)
    before = SunveilCourt()
    after = app.moss_court
    pair = pygame.Surface((3840, 1080))
    for name, court in [('before', before), ('after', after)]:
        app.moss_court = court
        court.apply_visuals(settings)
        app.draw_game(app.screen)
        assert game.snapshot() == snap
        assert court.hd and app.screen.get_size() == (1920, 1080)
        fit = court.x, court.y, court.size, court.height
        assert fit == (287, 276, 124, 74)
        pair.blit(app.screen, (0 if name == 'before' else 1920, 0))
        pygame.image.save(app.screen, OUT/f'{name}-{seed}.png')
    assert before.scenery == after.scenery
    for _, label, _, _ in before.scenery:
        assert before.rects[label][1:] == after.rects[label][1:]
    pygame.image.save(pair, OUT/f'comparison-{seed}.png')
    pygame.display.quit()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', action='store_true')
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    if args.capture:
        os.environ.update(SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy')
    review(args.seed, args.capture)
