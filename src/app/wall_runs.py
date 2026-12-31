"""Lay out multi-cell wall courses against the immutable maze edge graph."""
from collections import defaultdict
from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar

STEP_X, STEP_Y = 124, 74
SCALE = .54
RISE = 38
Point = tuple[int, int]
Edge = tuple[Point, Point]
N, E, S, W = 1, 2, 4, 8


PartT = TypeVar("PartT", bound="Part")


class Part(Protocol):
    """A prepared sprite or a region within its atlas."""

    @property
    def width(self) -> int:
        """Return the region width."""
        ...

    @property
    def height(self) -> int:
        """Return the region height."""
        ...

    def crop(self: PartT, box: tuple[int, int, int, int]) -> PartT:
        """Use a subset without rescaling."""
        ...


P = TypeVar("P", bound=Part)


@dataclass
class Stamp(Generic[P]):
    """A stone layer with its position and ground-depth coordinate."""

    depth: float
    image: P
    position: Point


class WallRuns(Generic[P]):
    """Assemble runs from a catalog of prepared multi-stone artwork."""

    def __init__(self, edges: set[Edge], origin: Point) -> None:
        """Derive one joint mask per vertex and retain the scene origin."""
        self.origin = origin
        self.nodes: dict[Point, int] = defaultdict(int)
        self.edges = edges
        for (x, y), (xx, yy) in edges:
            assert (xx-x, yy-y) in ((1, 0), (0, 1))
            self.nodes[x, y] |= E if x != xx else S
            self.nodes[xx, yy] |= W if x != xx else N
        self.stamps: list[Stamp[P]] = []
        self.course: P
        self.alt_course: P

    def point(self, x: int, y: int) -> Point:
        """Project a wall vertex through the existing full-HD grid."""
        return self.origin[0]+x*STEP_X, self.origin[1]+y*STEP_Y

    def crop(self, name: str, box: tuple[int, int, int, int],
             scale: float = SCALE) -> P:
        """Retrieve a prepared source piece for this placement."""
        raise NotImplementedError

    def place(self, depth: float, part: P, x: int, y: int) -> None:
        """Register a layer without changing its photographic proportions."""
        # Keep the heavier caps clear of pickups in the corridor behind.
        # Depth still follows the physical wall edge.
        self.stamps.append(Stamp(depth, part, (x, y+11)))

    def arm(self, x: int, y: int, side: int, mask: int) -> int:
        """Register the shoulder and return its connection coordinate."""
        if mask & (N | S):
            if mask & S:
                name, cx, base = "tee", 770, 650
                cut = 611 if side == W else 867
            elif mask & E and mask & W:
                name, cx, base = "east-west", 286, 240
                cut = 201 if side == W else 370
            elif side == E:
                name, cx, base, cut = "north-east", 1159, 268, 1297
            else:
                name, cx, base, cut = "north-west", 355, 650, 217
            # The node owns its center; each attached arm owns its half.
            l, r = sorted((cut, cx))
            top = {"tee": 540, "east-west": 131, "north-east": 160,
                   "north-west": 541}[name]
            bottom = {"tee": 688, "east-west": 284, "north-east": 311,
                      "north-west": 694}[name]
            part = self.crop(name, (l, top, r, bottom))
            self.place(y, part, x+round((l-cx)*SCALE),
                       y+round((top-base)*SCALE))
            return x+round((cut-cx)*SCALE)
        # A free horizontal tip keeps its terminal stone's curved silhouette.
        cx, base = (153 if side == E else 411), 240
        l, r = (85, 222) if side == E else (323, 484)
        part = self.crop("east-west", (l, 131, r, 284))
        left = x+round((l-cx)*SCALE)
        self.place(y, part, left, y+round((131-base)*SCALE))
        return left+part.width if side == E else left

    def horizontal(self, x0: int, x1: int, row: int) -> None:
        """Tile a continuous masonry course between genuine topology events."""
        x, y = self.point(x0, row)
        end, _ = self.point(x1, row)
        left = self.arm(x, y, E, self.nodes[x0, row])
        right = self.arm(end, y, W, self.nodes[x1, row])
        # Repeat plain courses so a length trim cannot cut through a rune.
        name, bounds = ("east-west", (151, 131, 470, 284))
        if (x0+row) % 3 == 0:
            name, bounds = ("tee", (632, 541, 943, 694))
        strip = self.crop(name, bounds)
        while left < right:
            width = min(strip.width, right-left)
            self.place(y, strip.crop((0, 0, width, strip.height)),
                       left, y+round((131-240)*SCALE))
            left += width

    def vertical(self, col: int, start: int, stop: int) -> None:
        """Build a vertical run and close its exposed south tip."""
        x, y = self.point(col, start)
        _, foot = self.point(col, stop)
        junction = self.nodes[col, start] & (E | W)
        lower_join = self.nodes[col, stop] & (E | W)
        # The perspective in the photographed long module narrows towards
        # its back. Repeat a near-field course for the continuous cap span.
        strip = self.course
        upper = y+round((653-650)*SCALE) if junction else y-RISE
        lower = foot-RISE if not lower_join else foot-48
        if not junction:
            # Exposed rear edge uses the natural crest of one capstone.
            # Its vertical face is hidden on this side of the wall.
            tip = self.crop("north-south", (711, 30, 825, 95))
            self.place(y-1, tip, x-tip.width//2, upper-tip.height//2)
            upper += tip.height//2
        start_y = upper
        while upper < lower:
            depth = min(foot-1, upper+RISE-.5)
            source = strip if (col+(upper-start_y)//strip.height) % 3 else (
                self.alt_course)
            height = min(source.height, lower-upper)
            self.place(depth, source.crop((0, 0, source.width, height)),
                       x-source.width//2, upper)
            upper += height
        if not lower_join:
            # The supplied terminal is photographed larger than a shaft stone.
            # Normalize the 133px block uniformly to the 104px shaft.
            scale = SCALE*104/133
            cap = self.crop("end-cap", (1201, 516, 1344, 665), scale)
            self.place(foot, cap, x-cap.width//2, foot+11-cap.height)

    def joint(self, col: int, row: int, mask: int) -> None:
        """Fill the joint once, removing the faces hidden by a south branch."""
        x, y = self.point(col, row)
        if mask & S:
            # Central T crown plus the first descending cap. Exclude the
            # photographed terminal face at the end of that descending arm.
            part = self.crop("tee", (711, 540, 828, 653))
            self.place(y+.5, part, x-part.width//2, y+round((540-650)*SCALE))
        elif mask == (N | E):
            part = self.crop("north-east", (1098, 140, 1159, 311))
            self.place(y, part, x-part.width, y+round((140-268)*SCALE))
        elif mask == (N | W):
            part = self.crop("north-west", (355, 520, 414, 694))
            self.place(y, part, x, y+round((520-650)*SCALE))

    def engrave(self, col: int, row: int, mask: int) -> None:
        """Place sparse surface detail while retaining the plain silhouette."""
        x, y = self.point(col, row)
        choice = (col*11+row*7) % 13
        if mask in (N, E, W) and choice in (0, 2, 5, 8):
            top = y-48 if mask in (E, W) else y-41
            part = self.crop("cyan", (680, 813, 849, 931), .17)
        elif mask in (N | E, N | W, E | S, S | W) and choice in (1, 6, 10):
            top = y-50
            part = self.crop("cross", (1197, 814, 1326, 932), .19)
        else:
            return
        self.place(y+.55, part, x-part.width//2, top)

    def layout(self) -> None:
        """Assemble segments and junctions in world coordinates."""
        self.stamps.clear()
        for (col, row), mask in sorted(self.nodes.items()):
            if mask & E and mask != (E | W):
                end = col+1
                while self.nodes[end, row] == (E | W):
                    end += 1
                self.horizontal(col, end, row)
            if mask & S and mask != (N | S):
                end = row+1
                while self.nodes[col, end] == (N | S):
                    end += 1
                self.vertical(col, row, end)
            if mask & (N | S) and mask & (E | W):
                self.joint(col, row, mask)
            self.engrave(col, row, mask)


def part_key(name: str, box: tuple[int, int, int, int], scale: float) -> str:
    """Identify a pre-baked crop by its source coordinates and scale."""
    return f"{name}:{','.join(map(str, box))}:{scale:.6f}"


@dataclass(frozen=True)
class AtlasPart:
    """Describe a source rectangle in the prepared course atlas."""

    x: int
    y: int
    width: int
    height: int

    def crop(self, box: tuple[int, int, int, int]) -> "AtlasPart":
        """Return a smaller region in the same atlas."""
        left, top, right, bottom = box
        return AtlasPart(self.x+left, self.y+top, right-left, bottom-top)


class AtlasRuns(WallRuns[AtlasPart]):
    """Use prepared rectangles so runtime composition needs only blits."""

    def __init__(self, edges: set[Edge], origin: Point,
                 catalog: dict[str, list[int]]) -> None:
        """Register the live wall graph with the prepared stone shapes."""
        super().__init__(edges, origin)
        self.catalog = {key: AtlasPart(*rect) for key, rect in catalog.items()}
        self.course = self.catalog["course"]
        self.alt_course = self.catalog["alternate"]

    def crop(self, name: str, box: tuple[int, int, int, int],
             scale: float = SCALE) -> AtlasPart:
        """Select a source region from the course atlas."""
        return self.catalog[part_key(name, box, scale)]
