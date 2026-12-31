"""Place optional Blender sockets along the native Moss Court wall graph."""
from app.wall_runs import AtlasPart, E, Edge, N, Point, S, Stamp, W, WallRuns

CORNERS = (N | E, E | S, S | W, W | N)
PIXEL_DROP = 29


class BlenderWallRuns(WallRuns[AtlasPart]):
    """Place one rendered 3D socket per live wall node."""

    def __init__(self, edges: set[Edge], origin: Point,
                 catalog: dict[str, list[int]]) -> None:
        """Register the atlas rectangles and their ground anchors."""
        super().__init__(edges, origin)
        self.regions = catalog

    def layout(self) -> None:
        """Register native socket renders and decorate selected elbows."""
        self.stamps.clear()
        for (col, row), mask in sorted(self.nodes.items()):
            style = 'plain'
            if mask in CORNERS:
                choice = (col * 7 + row * 11) % 9
                style = {0: 'cyan', 5: 'carved'}.get(choice, 'plain')
            sx, sy, w, h, ax, ay = self.regions[f'{mask}-{style}']
            x, y = self.point(col, row)
            self.stamps.append(Stamp(y, AtlasPart(sx, sy, w, h),
                                     (x-ax, y-ay+PIXEL_DROP)))
