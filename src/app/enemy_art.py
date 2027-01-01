"""Prepare directional replacement poses at the existing actor scale."""
from functools import lru_cache

import pygame

from app.graphics import UI_ART, image

ROSTERS = {1: {2: 0, 3: 1}, 2: {0: 2, 1: 4, 2: 3, 3: 5}}


@lru_cache(maxsize=32)
def poses(row: int, height: int
          ) -> tuple[pygame.Surface, dict[str, list[int]]]:
    """Keep a single scale and bottom-center anchor across all eight poses."""
    atlas = sheet()
    frames = [atlas.subsurface((240*i, 240*row, 240, 240)) for i in range(8)]
    factor = height/max(f.get_bounding_rect().h for f in frames)
    side = round(240*factor)
    page = pygame.Surface((8*side, side), pygame.SRCALPHA)
    rects = {}
    for i, frame in enumerate(frames):
        sprite = pygame.transform.smoothscale(frame, (side, side))
        page.blit(sprite, (side*i, 0))
        rects[f"turn{i//2}{i % 2}"] = [i*side, 0, side, side, side//2, side]
    return page, rects


@lru_cache(maxsize=1)
def sheet() -> pygame.Surface:
    """Load the prepacked concept-derived turnarounds once."""
    return image(UI_ART/'enemy-turns.png')
