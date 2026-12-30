"""Build cached orthographic wall surfaces from Moss Court's live edges."""
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from random import Random

import pygame

from app.wall_runs import (
    AtlasPart, E, Edge, N, Point, S, STEP_X, STEP_Y, Stamp, W, WallRuns,
)

HALF_X, HALF_Y = 36, 22
RISE, DROP = 58, 27
CORNERS = (N | E, E | S, S | W, W | N)


@dataclass(frozen=True)
class Footprint:
    """One disjoint ground region owned by a run or a junction."""

    rect: pygame.Rect
    direction: int
    depth: int
    terminal: bool = False


def intervals(left: int, right: int, target: int, salt: int
              ) -> Iterator[tuple[int, int]]:
    """Distribute a stone course across its full span with staggered joints."""
    size = right - left
    count = max(1, round(size / target))
    jitter = Random(salt)
    cuts = [left]
    for i in range(1, count):
        offset = (jitter.random() - .5) * min(13, size / count * .48)
        cuts.append(left + round(i * size / count + offset))
    yield from zip(cuts, (*cuts[1:], right))


class ProceduralWallRuns(WallRuns[AtlasPart]):
    """Construct and cache separate visible planes in actor depth order."""

    def __init__(self, edges: set[Edge], origin: Point, field: pygame.Rect,
                 materials: pygame.Surface) -> None:
        """Register the maze graph and prepared material samples."""
        super().__init__(edges, origin)
        self.field = field
        self.materials = materials
        self.layers: dict[int, list[tuple[pygame.Surface, pygame.Rect]]] = (
            defaultdict(list))
        self.atlas = pygame.Surface((1, 1), pygame.SRCALPHA)

    def junction(self, node: Point) -> bool:
        """Tell whether the node needs a shared center on both axes."""
        mask = self.nodes[node]
        return bool(mask & (N | S) and mask & (E | W))

    def footprints(self) -> Iterator[Footprint]:
        """Join collinear edges up to real terminals or shared centers."""
        for node, mask in sorted(self.nodes.items()):
            col, row = node
            x, y = self.point(col, row)
            joint = self.junction(node)
            if joint:
                yield Footprint(pygame.Rect(x-HALF_X, y-HALF_Y,
                                            2*HALF_X, 2*HALF_Y), 0, y)
            for direction, opposite, dc, dr in ((E, W, 1, 0), (S, N, 0, 1)):
                if not mask & direction or (mask & opposite and not joint):
                    continue
                end = col+dc, row+dr
                while self.nodes[end] & direction and not self.junction(end):
                    end = end[0]+dc, end[1]+dr
                xx, yy = self.point(*end)
                sign0 = 1 if joint else -1
                sign1 = -1 if self.junction(end) else 1
                if direction == E:
                    x0, x1 = x+sign0*HALF_X, xx+sign1*HALF_X
                    rect = pygame.Rect(x0, y-HALF_Y, x1-x0, 2*HALF_Y)
                    yield Footprint(rect, E, y)
                else:
                    y0, y1 = y+sign0*HALF_Y, yy+sign1*HALF_Y
                    rect = pygame.Rect(x-HALF_X, y0, 2*HALF_X, y1-y0)
                    yield Footprint(rect, S, yy, sign1 > 0)

    def add(self, depth: int, brush: pygame.Surface,
            rect: pygame.Rect) -> None:
        """Queue a clipped plane component at its ground depth."""
        if rect.colliderect(self.field):
            self.layers[depth].append((brush, rect))

    @staticmethod
    def weather(bitmap: pygame.Surface, phase: int, kind: int
                ) -> pygame.Surface:
        """Round the chipped profile and shade its exposed bevel in pixels."""
        w, h = bitmap.get_size()
        pixels = bytearray(pygame.image.tobytes(bitmap, 'RGBA'))
        rng = Random(phase)
        chips = rng.choices((0, 1, 2, 3), (2, 4, 2, 1), k=4)
        tooth = rng.randrange(max(w, 1))
        for y in range(h):
            for x in range(w):
                i = (y*w+x)*4
                east, south = w-1-x, h-1-y
                corner = min(x+y-chips[0], east+y-chips[1],
                             x+south-chips[2], east+south-chips[3])
                if corner < 0 or (y == 0 and x == tooth):
                    pixels[i+3] = 0
                    continue
                edge = min(x, y, east, south)
                if edge > 2:
                    continue
                wear = 1 + (phase+5*x+3*y) % 4
                warm = (17 if kind < 2 else 11) + wear
                bright = max(0, 3-min(y, x)) * warm // 3
                dark = max(0, 3-min(south, east)) * 7
                for channel, weight in enumerate((1., .87, .62)):
                    tone = pixels[i+channel] + round(bright*weight)-dark
                    pixels[i+channel] = max(0, min(tone, 255))
        return pygame.image.frombytes(bytes(pixels), (w, h), 'RGBA')

    def stone(self, rect: pygame.Rect, kind: int, phase: int,
              depth: int, gap: bool = True) -> None:
        """Rasterize one chipped material patch over a center or course."""
        if gap:
            rect = pygame.Rect(rect.x, rect.y, rect.w-1, rect.h-1)
        if rect.width < 1 or rect.height < 1:
            return
        w, h = rect.size
        surface = pygame.Surface(rect.size, pygame.SRCALPHA)
        sample = (phase * 7 + phase // 23) % 6
        u, v = phase % (97-w), (phase // 7) % (65-h)
        surface.blit(self.materials, (0, 0),
                     (sample*96+u, kind*64+v, w, h))
        self.add(depth, self.weather(surface, phase, kind), rect)

    def mortar(self, depth: int, rect: pygame.Rect) -> None:
        """Fill the recessed bed so joins never expose the ground."""
        backing = pygame.Surface(rect.size, pygame.SRCALPHA)
        backing.fill((54, 47, 35, 255))
        self.add(depth, backing, rect)

    def detail(self, depth: int, point: Point, variant: int) -> None:
        """Place an independently prepared carving or vegetation accent."""
        boxes = ((0, 192, 41, 29), (48, 192, 41, 29),
                 (96, 192, 25, 36), (144, 192, 24, 29))
        stamp = self.materials.subsurface(boxes[variant])
        rect = stamp.get_rect(midtop=point)
        self.add(depth, stamp, rect)

    def cap(self, piece: Footprint) -> None:
        """Build one shared center or a staggered cap along a whole run."""
        r = piece.rect.move(0, DROP-RISE)
        phase = r.left*53 + r.top*29
        if not piece.direction:
            col = (piece.rect.centerx-self.origin[0]) // STEP_X
            row = (piece.depth-self.origin[1]) // STEP_Y
            style = (col*7 + row*11) % 9
            if self.nodes[col, row] in CORNERS and style in (0, 5):
                self.stone(r, 0, phase, piece.depth, False)
                self.detail(piece.depth, (r.centerx, r.y+8), int(style == 0))
                return
            self.mortar(piece.depth, r)
            for lane in range(2):
                split = 27 + (phase+19*lane) % 21
                boxes = ((0, split), (split, r.w))
                for left, right in boxes:
                    box = pygame.Rect(r.x+left, r.y+lane*HALF_Y,
                                      right-left, HALF_Y)
                    self.stone(box, 0, phase+lane*113+left*7, piece.depth)
            if style == 2:
                self.detail(piece.depth, (r.x+12, r.bottom-10), 3)
            return

        vertical = piece.direction == S
        start, stop = (r.top, r.bottom) if vertical else (r.left, r.right)
        for lane in range(2):
            for a, b in intervals(start, stop, 24 if vertical else 39,
                                  phase + lane*129):
                if vertical:
                    rect = pygame.Rect(r.x+lane*HALF_X, a, HALF_X, b-a)
                    depth = (a+b)//2+RISE-DROP
                else:
                    rect = pygame.Rect(a, r.y+lane*HALF_Y, b-a, HALF_Y)
                    depth = piece.depth
                salt = phase + a*17 + lane*109
                self.mortar(depth, rect)
                self.stone(rect, 0, salt, depth)

    def facade(self, x0: int, x1: int, y: int, terminal: bool) -> None:
        """Project a south-facing boundary into three stone courses."""
        depth = y-HALF_Y
        top = y+DROP-RISE
        salt = x0*67 + y*37
        face = pygame.Rect(x0, top, x1-x0, RISE)
        self.mortar(depth, face)
        height = 0
        courses = (17, 19, 22) if terminal else (15, 21, 22)
        widths = (39, 34, 41) if terminal else (34, 44, 43)
        for course, amount in enumerate(courses):
            for left, right in intervals(x0, x1, widths[course],
                                         salt+course*181):
                block = pygame.Rect(left, top+height, right-left, amount)
                self.stone(block, 1 if course == 0 else 2,
                           salt+left+course*293, depth)
            height += amount
        if not terminal and face.width > 112 and salt % 5 < 2:
            x = x0+int(face.width*(.41 if salt % 2 else .72))
            self.detail(depth, (x, top-9), 2+salt % 2)

    def faces(self, pieces: list[Footprint]) -> None:
        """Merge exposed front boundaries and omit walls hidden at joins."""
        fronts: dict[tuple[int, bool], list[tuple[int, int]]] = (
            defaultdict(list))
        tops: dict[int, list[pygame.Rect]] = defaultdict(list)
        for piece in pieces:
            tops[piece.rect.top].append(piece.rect)
        for piece in pieces:
            box = piece.rect
            exposed = [(box.left, box.right)]
            for below in tops[box.bottom]:
                left, right = below.left, below.right
                split = [(a, min(b, left)) for a, b in exposed]
                split.extend((max(a, right), b) for a, b in exposed)
                exposed = [(a, b) for a, b in split if a < b]
            fronts[box.bottom, piece.terminal].extend(exposed)
        for (y, terminal), span in sorted(fronts.items()):
            if not span:
                continue
            joined: list[tuple[int, int]] = []
            for left, right in sorted(span):
                if joined and left <= joined[-1][1]:
                    joined[-1] = joined[-1][0], max(joined[-1][1], right)
                else:
                    joined.append((left, right))
            for left, right in joined:
                self.facade(left, right, y, terminal)

    def layout(self) -> None:
        """Pack per-depth static composites for the existing frame blitter."""
        self.stamps.clear()
        self.layers.clear()
        pieces = list(self.footprints())
        for piece in pieces:
            self.cap(piece)
        self.faces(pieces)
        vertical = 0
        regions = []
        for depth, layers in sorted(self.layers.items()):
            bound = layers[0][1].unionall([r for _, r in layers[1:]])
            clip = bound.clip(self.field)
            regions.append((depth, layers, clip, vertical))
            vertical += clip.h
        self.atlas = pygame.Surface((self.field.w, max(1, vertical)),
                                    pygame.SRCALPHA)
        for depth, layers, clip, offset in regions:
            self.atlas.set_clip((0, offset, clip.w, clip.h))
            for bitmap, rect in layers:
                xy = rect.x-clip.x, offset+rect.y-clip.y
                self.atlas.blit(bitmap, xy)
            part = AtlasPart(0, offset, clip.w, clip.h)
            self.stamps.append(Stamp(depth, part, clip.topleft))
        self.atlas.set_clip(None)
        self.layers.clear()
