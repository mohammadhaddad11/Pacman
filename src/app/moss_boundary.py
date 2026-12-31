"""Map theme boundary modules onto the immutable projected perimeter."""
from collections.abc import Callable
from dataclasses import dataclass
import json
from pathlib import Path

from app.graphics import UI_ART, image
from core.maze import Edge, Maze

Entry = tuple[float, str, int, int]
Projection = Callable[[float, float], tuple[int, int]]
MANIFEST = UI_ART/"moss-boundary.json"
BACKGROUND = UI_ART/"moss-boundary-background.png"


@dataclass(frozen=True)
class BoundarySettings:
    """Independent pilot settings for reversible exterior treatments."""

    enabled: bool = True
    columns: bool = True
    foliage: bool = True
    seed: int = 7
    arch_scale: float = 1.


def edge_side(edge: Edge, maze: Maze) -> str | None:
    """Identify actual perimeter edges without closing an opening."""
    (r, c), (rr, cc) = edge
    if r == rr:
        if r == 0:
            return "north"
        if r == maze.height:
            return "south"
    elif c == cc:
        if c == 0:
            return "west"
        if c == maze.width:
            return "east"
    return None


class BoundaryKit:
    """Select pre-baked directional modules and fit a single portal."""

    def __init__(self, manifest: Path = MANIFEST) -> None:
        """Load reusable size pages and their named theme slots."""
        data = json.loads(manifest.read_text(encoding="utf-8"))
        self.pages: dict[str, dict[str, list[int]]] = data["pages"]
        self.size = 0

    def load(self, size: int) -> None:
        """Use prepared native pixels for the current projected tile size."""
        if self.size != size:
            self.atlas = image(UI_ART/f"moss-boundary{size}.png")
            self.rects = {f"boundary_{key}": rect
                          for key, rect in self.pages[str(size)].items()}
            self.size = size

    def perimeter(self, maze: Maze, point: Projection,
                  settings: BoundarySettings) -> list[Entry]:
        """Register masonry on closed edges and landmarks outside the board."""
        entries: list[Entry] = []
        width, height = maze.width, maze.height
        middle = width / 2
        windows = {width//4: "southA", width-1-width//4: "southB"}
        closed = set()

        def place(name: str, r: float, c: float, depth: float) -> None:
            x, y = point(r, c)
            entries.append((depth, "boundary_"+name, x, y))

        for edge in maze.edges:
            side = edge_side(edge, maze)
            if side is None:
                continue
            (r, c), _ = edge
            closed.add((side, r, c))
            variant = (c+settings.seed) % 3
            if side == "north":
                ivy = settings.foliage and not variant
                name = "north1" if ivy else "north0"
            elif side == "south":
                name = windows.get(c, "south0" if variant else "south1")
                if abs(c+.5-middle) < .8:
                    name = "southLip"
            else:
                name = side+"Rail" if height*.55 <= r < height*.84 else side
            depth = height+1 if name == "southLip" else float(r)
            place(name, r, c, depth)
            if (side == "north" and settings.columns and c > 0
                    and abs(c-middle) > 1 and (c+settings.seed) % 4 == 0):
                place("column", r, c, .006)

        # The current provider seals the exterior. Respect a real opening if
        # a future layout supplies one under the north portal.
        shut = ("north", 0, width//2) in closed
        gate = f"gate{min(3, round((1-settings.arch_scale)*10))}"
        place(gate if shut else "gateOpen", 0, middle, .014)
        for sign in (-1, 1):
            for name, fraction in (("smallFall", .39), ("banner", .235),
                                   ("torch", .13)):
                col = middle+sign*fraction*width
                if ("north", 0, int(col)) in closed:
                    place(name, 0, col, .016)
            west = sign == -1
            col = 0 if west else width
            side = "west" if west else "east"
            statue = "mourner" if west else "orb"
            fall = "largeWest" if west else "largeEast"
            for name, fraction in ((statue, .31),
                                   ("pool", .85),
                                   (fall, .80)):
                row = fraction*height
                if (side, int(row), col) in closed:
                    place(name, row, col+sign*.51, row)
            place("torch", height+.63, middle+sign*.81, height+.65)
        place("stairs", height+.99, middle, height+.99)
        for name, r, c in (("NW", 0, 0), ("NE", 0, width),
                           ("SW", height, 0), ("SE", height, width)):
            place(name, r, c, r+.02)
        return entries
