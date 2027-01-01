"""Sunveil, a fixed-camera Classic Level 1 preview with live edge topology."""
from functools import lru_cache
from random import Random

import pygame

from app.graphics import image
from assets import ROOT as ASSETS
from app.hd_court import FullHDCourt
from app.moss_boundary import edge_side
from app.wall_runs import N, E, S, W
from core.maze import Maze

ROOT = ASSETS / "sunveil"
scene_image = lru_cache(maxsize=4)(image)
Point = tuple[int, int]
TURNS = (N | E, E | S, S | W, W | N)


def connections(maze: Maze) -> dict[Point, int]:
    """Assign shared vertices and midpoints once, using only real edges."""
    nodes: dict[Point, int] = {}
    for edge in sorted(maze.edges):
        if edge_side(edge, maze) is not None:
            continue
        (row, col), (r, c) = edge
        first, last = (2*col, 2*row), (2*c, 2*r)
        middle = (col+c, row+r)
        start, end = (E, W) if row == r else (S, N)
        nodes[first] = nodes.get(first, 0) | start
        nodes[last] = nodes.get(last, 0) | end
        nodes[middle] = start | end
    return nodes


def palette(nodes: dict[Point, int]) -> dict[Point, int]:
    """Space jewel settings and trail foliage over exposed pairs of stones."""
    rng = Random(581)
    stones: dict[Point, int] = {}
    for x, y in sorted(nodes, key=lambda p: (p[1], p[0])):
        mask = nodes[x, y]
        neighbors = (stones.get((x-1, y)), stones.get((x, y-1)))
        choices = [i for i in (0, 1, 2, 3, 4, 5, 6, 16, 18, 20,
                               21, 22, 23, 24, 25, 26, 27)
                   if i not in neighbors]
        index = rng.choice(choices)
        if mask & S and not mask & (E | W):
            index = rng.choice(choices[:8])
        if mask in TURNS or mask.bit_count() >= 3:
            if rng.random() < .46 and not any(
                    stones.get((x+i, y+j)) in (15, 17, 19)
                    for i in range(-3, 4) for j in range(-2, 1)):
                index = rng.choice((15, 17, 19))
        stones[x, y] = index
    max_x = max((x for x, _ in nodes), default=0)
    planted: list[Point] = []
    for x, y in sorted(nodes):
        if not nodes[x, y] & E or nodes[x, y] & S:
            continue
        if nodes[x+1, y] & S or x == 0 or x+1 == max_x:
            continue
        if any(stones[pos] in (15, 17, 19)
               for pos in ((x, y), (x+1, y))):
            continue
        if any(abs(a-x) < 4 and abs(b-y) < 3 for a, b in planted):
            continue
        if rng.random() < .38:
            start = rng.choice((7, 12, 28, 30, 33, 35, 37, 40))
            planted.append((x, y))
            stones[x, y], stones[x+1, y] = start, start+1
    return stones


def placement(x: int, y: int, mask: int, field: pygame.Rect,
              half_row: int = 37, pitch: int = 62, rise: int = 31
              ) -> tuple[pygame.Rect, int]:
    """Meet the exterior on a full top plane with no legacy edge fragments."""
    cx = field.left+x*pitch
    cy = field.top+y*half_row
    rect = pygame.Rect(cx-pitch//2, cy-rise, pitch,
                       half_row if mask & S else 70)
    profile = mask
    if y == 1:
        rect.y = field.top
        rect.h = 2*half_row-rise
        profile = 16
    elif cy == field.bottom:
        profile = 17
    return rect, profile


class SunveilCourt(FullHDCourt):
    """Register one prepainted plane per occupied half-cell at native scale."""

    page_file = ROOT/"page.png"
    shade_file = ROOT/"shade.png"
    choose = staticmethod(palette)
    wall_rise = 31
    wall_clip: pygame.Rect | None = None

    def prepare_exterior(self, maze: Maze) -> None:
        """Cache all junctions and contacts before the first frame."""
        if not self.hd:
            super().prepare_exterior(maze)
            return
        self.new_stone = True
        self.lamps.extend((self.x+x, self.y+y) for x, y in self.torch_points)
        self.interior = scene_image(self.page_file).copy()
        shade = image(self.shade_file)
        self.contact_floor = self.floor.copy()
        self.scenery.clear()
        field = pygame.Rect(self.x, self.y, self.size*maze.width,
                            self.height*maze.height)
        # Whole half-cell steps can extend slightly under the painted border.
        visible = self.wall_clip or field
        nodes = connections(maze)
        stones = self.choose(nodes)
        for (x, y), mask in sorted(nodes.items()):
            cx, cy = self.point(y/2, x/2)
            if y == 0:
                continue
            pitch = self.size//2
            rect, profile = placement(x, y, mask, field, self.height//2,
                                      pitch, self.wall_rise)
            clip = rect.clip(visible)
            if not clip:
                continue
            key = f'wall_stone_{x}_{y}'
            sx = pitch*stones[x, y]+clip.x-rect.x
            sy = 70*profile+clip.y-rect.y
            self.rects[key] = [sx, sy, clip.w, clip.h, 0, 0]
            self.scenery.append((y/2, key, clip.x, clip.y))
            self.contact_floor.blit(shade, (cx-self.x-50, cy-self.y-54))
