"""Lay out the optional large-stone set on the existing full-HD wall graph."""
from app.wall_runs import (AtlasPart, E, Edge, N, Point, S, Stamp, STEP_Y, W,
                           WallRuns)

WIDTH = 55
TOP = 54


class SourceStoneRuns(WallRuns[AtlasPart]):
    """Place original stone courses without stretching their source planes."""

    def __init__(self, edges: set[Edge], origin: Point,
                 catalog: dict[str, list[int]]) -> None:
        """Initialize the shared graph without legacy course dependencies."""
        super().__init__(edges, origin)
        self.catalog = {key: AtlasPart(*rect) for key, rect in catalog.items()}

    def place_run(self, key: str, start: int, stop: int, fixed: int,
                  depth: float, vertical: bool = False) -> None:
        """Repeat a source course at native scale, trimming at the sockets."""
        strip = self.catalog[key]
        cursor = start
        while cursor < stop:
            span = min(stop-cursor, strip.height if vertical else strip.width)
            if vertical:
                part = strip.crop((0, 0, strip.width, span))
                self.stamps.append(self.layer(depth+cursor-start, part,
                                              fixed, cursor))
            else:
                part = strip.crop((0, 0, span, strip.height))
                self.stamps.append(self.layer(depth, part, cursor, fixed))
            cursor += span

    @property
    def continuous(self) -> bool:
        """Larger review pages include their wider cap geometry."""
        return self.catalog["south"].width > WIDTH

    def course_run(self, key: str, start: int, stop: int, fixed: int,
                   depth: float, vertical: bool = False) -> None:
        """Share a world-aligned course across every span on that axis."""
        strip = self.catalog[key]
        length = strip.height if vertical else strip.width
        origin = self.origin[int(vertical)]
        axis = fixed - self.origin[int(not vertical)]
        # One phase per parallel axis. Connected pieces never restart at
        # socket trims. Offset by axis to vary the moss pattern across lanes.
        cursor = start
        while cursor < stop:
            offset = (cursor-origin+axis//4) % length
            span = min(stop-cursor, length-offset)
            if vertical:
                # Split only the draw order, retaining the same source phase
                # on either side of an actor's row-center depth.
                step = STEP_Y//2
                ground = int(depth)+cursor-start
                span = min(span, step-(ground-self.origin[1]) % step)
                part = strip.crop((0, offset, strip.width, offset+span))
                self.stamps.append(self.layer(ground+span/2, part,
                                              fixed, cursor))
            else:
                part = strip.crop((offset, 0, offset+span, strip.height))
                self.stamps.append(self.layer(depth, part, cursor, fixed))
            cursor += span

    @staticmethod
    def layer(depth: float, part: AtlasPart, x: int, y: int
              ) -> "Stamp[AtlasPart]":
        """Register an atlas region at native screen coordinates."""
        return Stamp(depth, part, (x, y))

    def horizontal(self, x0: int, x1: int, row: int) -> None:
        """Run sideways between corner or terminal boundaries."""
        x, y = self.point(x0, row)
        end, _ = self.point(x1, row)
        for col, px, sign in ((x0, x, -1), (x1, end, 1)):
            if self.nodes[col, row] in (E, W):
                name = "left-tip" if sign < 0 else "right-tip"
                cap = self.catalog[name]
                self.stamps.append(self.layer(y, cap, px-cap.width//2, y-TOP))
        if self.continuous:
            inset = self.catalog["south"].width//2-3
            self.course_run("east", x+inset, end-inset, y-TOP, y)
            return
        key = "east" if (x0+row) % 3 else "east-alt"
        self.place_run(key, x+27, end-27, y-TOP, y)

    def vertical(self, col: int, start: int, stop: int) -> None:
        """Draw the vertical cap and retain front faces at genuine ends."""
        x, y = self.point(col, start)
        _, foot = self.point(col, stop)
        width = self.catalog["south"].width
        strip_x = x-width//2
        north_tip = self.nodes[col, start] == S
        south_tip = self.nodes[col, stop] == N
        top = y-TOP+18
        if north_tip:
            tip = self.catalog["north-tip"]
            a = y-TOP
            self.stamps.append(self.layer(y-1, tip, strip_x, a))
            top = a+tip.height
        bottom = foot-TOP+1
        if south_tip:
            tip = self.catalog["south-tip"]
            self.stamps.append(self.layer(foot, tip, strip_x, bottom))
        if self.continuous:
            # The cap stays underneath the elbow where their alpha edges
            # meet. The cut at a south tip shares its centerline exactly.
            if not north_tip:
                top = y-TOP+min(43, round(width*.62))-2
            self.course_run("south", top, bottom+2, strip_x, top+TOP,
                            vertical=True)
        else:
            self.place_run("south", top, bottom, strip_x, top+TOP,
                           vertical=True)

    def engrave(self, col: int, row: int, mask: int) -> None:
        """The capstone artwork already contains the selected engravings."""

    def joint(self, col: int, row: int, mask: int) -> None:
        """Keep original elbow engravings sparse and retain existing tees."""
        x, y = self.point(col, row)
        kind = {N | E: "NE", N | W: "NW", S | E: "SE", S | W: "SW"}
        if mask not in kind:
            key = "existing-tee"
        elif mask == (N | E) or (col*7+row*11) % 5 < 2:
            key = kind[mask]
        else:
            key = "plain-elbow"
        part = self.catalog[key]
        if mask & S:
            # Keep only the top across a south-going connection.
            if key != "existing-tee":
                height = min(43, part.height)
                part = part.crop((0, 0, part.width, height))
        self.stamps.append(self.layer(y+.1, part, x-part.width//2, y-TOP))
