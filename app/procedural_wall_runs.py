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
COMPONENT_SAMPLE = pygame.Rect(235, 126, 317, 192)
ComponentKey = tuple[int, int, int, int]


def component_key(rect: pygame.Rect, kind: int, phase: int) -> ComponentKey:
    """Choose an offline mesh variant and its exact native footprint."""
    count = 8 if kind in (0, 7) else 6 if kind < 3 else 1
    variant = phase if kind == 8 else ((phase * 17) ^ (phase // 13)) % count
    return kind, rect.w, rect.h, variant


def in_component_sample(rect: pygame.Rect, depth: int, origin: Point) -> bool:
    """Limit the experiment to the center-left runs and their elbows."""
    return COMPONENT_SAMPLE.collidepoint(rect.centerx-origin[0],
                                         depth-origin[1])


@dataclass(frozen=True)
class StoneComponents:
    """Native Blender sprites with pixel offsets relative to each part."""

    atlas: pygame.Surface
    regions: dict[str, list[int]]
    varied: bool = False
    def get(self, key: ComponentKey
            ) -> tuple[pygame.Surface, int, int] | None:
        """Retrieve an individually rendered part and its trim offset."""
        region = self.regions.get('-'.join(map(str, key)))
        if region is None:
            return None
        x, y, w, h, dx, dy = region
        return self.atlas.subsurface((x, y, w, h)), dx, dy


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


def minimum_cap_length(step: int) -> int:
    """Keep a substantial dressed stone between adjacent transverse cuts."""
    return 27 if step in (24, 41) else 44


def paired_segments(left: int, stop: int, step: int, phase: int
                    ) -> list[tuple[int, int]]:
    """Fit varied pairs with a guaranteed minimum between shared seams."""
    length = stop-left
    minimum = minimum_cap_length(step)
    swing = 10 if step in (24, 41) else 16
    maximum = step+swing
    needed = (length+maximum-1)//maximum
    count = min(length//minimum, max(round(length/step), needed))
    if count <= 1:
        return [(left, stop)]
    variation = ([-1, 0, 1]*count)[:count]
    Random(phase).shuffle(variation)
    remaining = length
    cuts = [left]
    for index, offset in enumerate(variation, 1):
        after = count-index
        least = max(minimum, remaining-after*maximum)
        most = min(maximum, remaining-after*minimum)
        target = round(length/count + offset*swing*.72)
        width = max(least, min(most, target))
        cuts.append(cuts[-1]+width)
        remaining -= width
    return list(zip(cuts, cuts[1:]))


def cap_courses(start: int, stop: int, step: int, phase: int,
                review: tuple[int, int] | None
                ) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """Share every transverse cut inside the paired masonry section."""
    legacy_step = {68: 39, 41: 24}.get(step, step)
    first = list(intervals(start, stop, legacy_step, phase))
    second = list(intervals(start, stop, legacy_step, phase+129))
    if review is None:
        return first, second
    low, high = review
    selected = [(a, b) for a, b in first if low <= (a+b)//2 < high]
    if not selected:
        return first, second
    left, right = selected[0][0], selected[-1][1]
    minimum = minimum_cap_length(step)
    if right-left < minimum:
        previous = [a for a, b in first if b == left]
        following = [b for a, b in first if a == right]
        if following:
            right = following[0]
        elif previous:
            left = previous[0]
    if left-start < minimum:
        left = start
    if stop-right < minimum:
        right = stop
    pairs = paired_segments(left, right, step, phase)

    def join(course: list[tuple[int, int]]) -> list[tuple[int, int]]:
        """Keep legacy surface spans outside the local comparison."""
        before = [(a, min(b, left)) for a, b in course if a < left]
        after = [(max(a, right), b) for a, b in course if b > right]
        minimum = minimum_cap_length(step)
        if len(before) > 1 and before[-1][1]-before[-1][0] < minimum:
            before[-2:] = [(before[-2][0], left)]
        if len(after) > 1 and after[0][1]-after[0][0] < minimum:
            after[:2] = [(right, after[1][1])]
        return before + pairs + after

    return join(first), join(second)


class ProceduralWallRuns(WallRuns[AtlasPart]):
    """Construct and cache separate visible planes in actor depth order."""

    def __init__(self, edges: set[Edge], origin: Point, field: pygame.Rect,
                 materials: pygame.Surface,
                 components: StoneComponents | None = None) -> None:
        """Register the maze graph and prepared material samples."""
        super().__init__(edges, origin)
        self.field = field
        self.materials = materials
        self.components = components
        self.layers: dict[int, list[tuple[pygame.Surface, pygame.Rect]]] = (
            defaultdict(list))
        self.overhangs: dict[int, list[tuple[pygame.Surface, pygame.Rect]]] = (
            defaultdict(list))
        self.atlas = pygame.Surface((1, 1), pygame.SRCALPHA)

    @property
    def varied_caps(self) -> bool:
        """Use the experimental lengths only with their matched page."""
        return self.components is not None and self.components.varied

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

    def cap_footprints(self, pieces: list[Footprint]
                       ) -> Iterator[Footprint]:
        """Continue cap courses through any aligned arms of a junction."""
        if not self.varied_caps:
            yield from pieces
            return
        runs: dict[tuple[int, int], list[pygame.Rect]] = defaultdict(list)
        for piece in pieces:
            r = piece.rect
            direction = piece.direction
            if not direction:
                col = (r.centerx-self.origin[0])//STEP_X
                row = (r.centery-self.origin[1])//STEP_Y
                mask = self.nodes[col, row]
                if mask & (E | W) == (E | W):
                    direction = E
                elif mask & (N | S) == (N | S):
                    direction = S
                else:
                    yield piece
                    continue
            across = r.centery if direction == E else r.centerx
            runs[direction, across].append(r)
        for (direction, across), parts in sorted(runs.items()):
            axis = 0 if direction == E else 1
            joined: list[pygame.Rect] = []
            for r in sorted(parts, key=lambda item: item[axis]):
                if joined and joined[-1][axis]+joined[-1][axis+2] == r[axis]:
                    joined[-1] = joined[-1].union(r)
                else:
                    joined.append(r)
            for r in joined:
                depth = across if direction == E else r.bottom-HALF_Y
                yield Footprint(r, direction, depth)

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

    def component(self, rect: pygame.Rect, kind: int, phase: int,
                  depth: int) -> bool:
        """Queue a baked silhouette at the same procedural depth."""
        if self.components is None or not in_component_sample(
                rect, depth, self.origin):
            return False
        hit = self.components.get(component_key(rect, kind, phase))
        if hit is None:
            return False
        source, dx, dy = hit
        position = rect.centerx+dx, rect.centery+dy
        stamp = source.get_rect(topleft=position)
        if kind in (0, 3, 4, 5, 6, 7, 8) and stamp.colliderect(self.field):
            self.overhangs[depth].append((source, stamp))
        elif kind in (1, 2):
            self.add(depth, source, stamp)
        return True

    def stone(self, rect: pygame.Rect, kind: int, phase: int,
              depth: int, gap: bool = True) -> None:
        """Rasterize one chipped material patch over a center or course."""
        native_cap = (self.varied_caps and kind in (0, 7)
                      and in_component_sample(rect, depth, self.origin))
        if gap and not native_cap:
            rect = pygame.Rect(rect.x, rect.y, rect.w-1, rect.h-1)
        if rect.width < 1 or rect.height < 1:
            return
        if self.component(rect, kind, phase, depth):
            return
        if kind == 7:
            kind = 0
        w, h = rect.size
        surface = pygame.Surface(rect.size, pygame.SRCALPHA)
        sample = (phase * 7 + phase // 23) % 6
        sw, sh = min(w, 96), min(h, 64)
        u, v = phase % (97-sw), (phase // 7) % (65-sh)
        surface.blit(self.materials, (0, 0),
                     (sample*96+u, kind*64+v, sw, sh))
        self.add(depth, self.weather(surface, phase, kind), rect)

    def mortar(self, depth: int, rect: pygame.Rect) -> None:
        """Fill the recessed bed so joins never expose the ground."""
        backing = pygame.Surface(rect.size, pygame.SRCALPHA)
        backing.fill((54, 47, 35, 255))
        ox, oy = self.origin
        sample = COMPONENT_SAMPLE
        if self.varied_caps and sample.top <= depth-oy < sample.bottom:
            left = max(rect.left, ox+sample.left)
            right = min(rect.right, ox+sample.right)
            if left < right:
                patch = (left-rect.x, 0, right-left, rect.h)
                backing.fill((76, 69, 61, 255), patch)
        self.add(depth, backing, rect)

    def detail(self, depth: int, point: Point, variant: int) -> None:
        """Place an independently prepared carving or vegetation accent."""
        boxes = ((0, 192, 41, 29), (48, 192, 41, 29),
                 (96, 192, 25, 36), (144, 192, 24, 29))
        stamp = self.materials.subsurface(boxes[variant])
        rect = stamp.get_rect(midtop=point)
        if variant < 2 or not self.component(rect, variant+3, 0, depth):
            self.add(depth, stamp, rect)

    def cap(self, piece: Footprint) -> None:
        """Build one shared center or two matched capstone rows."""
        r = piece.rect.move(0, DROP-RISE)
        phase = r.left*53 + r.top*29
        if not piece.direction:
            col = (piece.rect.centerx-self.origin[0]) // STEP_X
            row = (piece.depth-self.origin[1]) // STEP_Y
            style = (col*7 + row*11) % 9
            if self.nodes[col, row] in CORNERS and style in (0, 5):
                if self.component(r, 3+int(style == 0), phase, piece.depth):
                    if style == 0:
                        ivy = pygame.Rect(r.x+1, r.bottom-7, 24, 29)
                        self.component(ivy, 6, 0, piece.depth)
                    return
                self.stone(r, 0, phase, piece.depth, False)
                self.detail(piece.depth, (r.centerx, r.y+8), int(style == 0))
                return
            if self.varied_caps:
                mask = self.nodes[col, row]
                if not self.component(r, 8, mask, piece.depth):
                    self.stone(r, 0, phase, piece.depth, False)
                if style in (2, 7):
                    ivy = pygame.Rect(r.x+9, r.bottom-7, 25, 36)
                    self.component(ivy, 5, 0, piece.depth)
                return
            self.mortar(piece.depth, r)
            for lane in range(2):
                if self.varied_caps and in_component_sample(
                        r, piece.depth, self.origin):
                    split = HALF_X
                else:
                    split = 27 + (phase+19*lane) % 21
                boxes = ((0, split), (split, r.w))
                for left, right in boxes:
                    box = pygame.Rect(r.x+left, r.y+lane*HALF_Y,
                                      right-left, HALF_Y)
                    self.stone(box, 0, phase+lane*113+left*7, piece.depth)
            if style == 2:
                self.detail(piece.depth, (r.x+12, r.bottom-10), 3)
            if style == 7 and self.nodes[col, row] in CORNERS:
                ivy = pygame.Rect(r.x+9, r.bottom-7, 25, 36)
                self.component(ivy, 5, 0, piece.depth)
            return

        self.cap_run(piece, r, phase)

    def cap_run(self, piece: Footprint, cap: pygame.Rect, phase: int) -> None:
        """Vary the selected courses and keep the same socket cuts."""
        vertical = piece.direction == S
        start, stop = ((cap.top, cap.bottom) if vertical else
                       (cap.left, cap.right))
        step = 41 if vertical else 68
        review = (start, stop) if self.varied_caps else None
        for lane, course in enumerate(cap_courses(start, stop, step, phase,
                                                  review)):
            for a, b in course:
                if vertical:
                    rect = pygame.Rect(cap.x+lane*HALF_X, a, HALF_X, b-a)
                    depth = (a+b)//2+RISE-DROP
                else:
                    rect = pygame.Rect(a, cap.y+lane*HALF_Y, b-a, HALF_Y)
                    depth = piece.depth
                salt = phase+a*17+lane*109
                self.mortar(depth, rect)
                direction = 7 if vertical and self.varied_caps else 0
                self.stone(rect, direction, salt, depth)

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
        if self.varied_caps and in_component_sample(face, depth, self.origin):
            for offset, opacities in ((9, (52, 40, 26, 12)),
                                      (RISE-3, (10, 24, 38))):
                shadow = pygame.Surface((face.width, len(opacities)),
                                        pygame.SRCALPHA)
                for row, opacity in enumerate(opacities):
                    shadow.fill((23, 19, 13, opacity), (0, row, face.width, 1))
                self.add(depth, shadow,
                         shadow.get_rect(topleft=(face.x, top+offset)))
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
        for piece in self.cap_footprints(pieces):
            self.cap(piece)
        self.faces(pieces)
        for depth, lip in self.overhangs.items():
            self.layers[depth].extend(lip)
        self.overhangs.clear()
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
