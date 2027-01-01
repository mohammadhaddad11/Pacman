"""Build Classic wall variants from unprojected, transparent relief masters."""
from functools import lru_cache

import pygame

from app.classic_themes import Ornaments, Point
from app.graphics import image
from app.sunveil.court import ROOT, SunveilCourt


@lru_cache(maxsize=32)
def master(name: str) -> pygame.Surface:
    """Premultiply before filtering so hidden RGB cannot tint the edges."""
    return image(ROOT/'ornaments'/f'{name}.png').premul_alpha()


@lru_cache(maxsize=128)
def relief(name: str, size: Point, engraved: bool) -> pygame.Surface:
    """Fit once, adding a recessed lip or contact shadow inside the cap."""
    art = master(name)
    box = pygame.Rect((0, 0), size)
    area = box.inflate(-6, -4)
    if engraved:
        area.inflate_ip(-area.width//5, -area.height//6)
    scale = min(area.w/art.get_width(), area.h/art.get_height())
    target = pygame.Rect(0, 0, max(1, round(art.get_width()*scale)),
                         max(1, round(art.get_height()*scale)))
    target.center = box.center
    stamp = pygame.transform.smoothscale(art, target.size)
    result = pygame.Surface(size, pygame.SRCALPHA)
    # Keep the lip inside the padding. Both buffers use premultiplied alpha.
    shade = stamp.copy()
    shade.fill((0, 0, 0, 140), special_flags=pygame.BLEND_RGBA_MULT)
    result.blit(shade, target.move(0, -1 if engraved else 1),
                special_flags=pygame.BLEND_PREMULTIPLIED)
    if engraved:
        lip = stamp.copy()
        lip.fill((255, 229, 185, 0), special_flags=pygame.BLEND_RGBA_ADD)
        lip = lip.premul_alpha()
        lip.fill((92, 85, 77, 92), special_flags=pygame.BLEND_RGBA_MULT)
        result.blit(lip, target.move(0, 1),
                    special_flags=pygame.BLEND_PREMULTIPLIED)
        stamp.fill((154, 154, 154, 154),
                   special_flags=pygame.BLEND_RGBA_MULT)
    result.blit(stamp, target, special_flags=pygame.BLEND_PREMULTIPLIED)
    return result


def face(court: SunveilCourt, key: str, height: int) -> pygame.Rect | None:
    """Exclude clipped edges, front faces, mortar and exterior attachments."""
    _, sy, w, h = court.rects[key][:4]
    if court.hd:
        if w != court.size//2 or sy % 70 or sy//70 >= 16:
            return None
        return pygame.Rect(0, 2, w, min(height, h)-2)
    # Modular sprites contain a small central cap between connecting arms.
    return pygame.Rect(round(w/3), round(.20*w), round(w/3), round(.21*w))


def spread(points: list[Point], count: int) -> list[Point]:
    """Use farthest-point sampling for deterministic, separated stones."""
    if not points:
        return []
    distances = dict.fromkeys(sorted(points), 0)
    chosen = []
    for _ in range(min(count, len(points))):
        point = max(distances, key=distances.__getitem__)
        chosen.append(point)
        del distances[point]
        x, y = point
        for p, previous in distances.items():
            d = (p[0]-x)**2+(p[1]-y)**2
            distances[p] = min(previous, d) if previous else d
    return chosen


def decorate(court: SunveilCourt, style: Ornaments) -> dict[Point, str]:
    """Cache decorated copies with the plain tile's size and depth anchor."""
    caps = {}
    total = 0
    for _, key, x, y in court.scenery:
        if not (key.startswith('wall_stone_') or
                (key.startswith('wall') and key[4:].isdigit())):
            continue
        total += 1
        box = face(court, key, style['face_height'])
        if box and min(box.size) >= 7:
            caps[x, y] = key, box
    marks = {}
    cuts = style['engravings']
    for i, point in enumerate(spread(list(caps), 2*round(total*.05))):
        key, box = caps[point]
        engraved = bool(i % 2)
        name = cuts[(i//2) % len(cuts)] if engraved else style['crest']
        region = court.rects[key][:4]
        tile = court.scenery_atlas(key).subsurface(region).copy()
        tile.blit(relief(name, box.size, engraved), box,
                  special_flags=pygame.BLEND_PREMULTIPLIED)
        court.decorated[key, point[0], point[1]] = tile
        marks[point] = name
    return marks
