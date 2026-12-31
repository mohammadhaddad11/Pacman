"""One sprite renderer for both modes, using ground-space painter order."""
from dataclasses import dataclass
import json

import pygame

from app.board import BOARD, Viewport
from app.graphics import RGB, UI_ART, WIDTH, image, rule
from app.themes import for_level
from core.engine import ActorView, EnemyState, Snapshot
from core.maze import Direction

ART = UI_ART
BACKGROUND = (17, 25, 28)
MIXED = ("beast", "brute", "guardian", "slime0")
SLIMES = ("slime0", "slime1", "slime2", "slime3")


@dataclass(frozen=True)
class Stamp:
    """A draw command with a ground depth and a bitmap anchor."""

    key: str
    x: int
    y: int
    depth: int
    anchor: str = "corner"


class DungeonRenderer:
    """Draw the reference kit and retain the older themes for later review."""

    def __init__(self, fixture: bool = False) -> None:
        """Initialize without touching graphics until a board is drawn."""
        self.fixture = fixture
        self.reference = True
        self.viewport: Viewport | None = None
        self.stage: tuple[object, int] | None = None
        self.ground: pygame.Surface | None = None
        self.art: dict[tuple[str, int], pygame.Surface] = {}
        self.tables: dict[str, dict[str, dict[str, tuple[int, ...]]]] = {}
        self.walls: list[Stamp] = []

    def label(self, level: int) -> tuple[str, str, RGB]:
        """Return the single shared theme name for the current stage."""
        theme = for_level(1 if self.fixture else level)
        view = "Elevated top-down" if self.fixture else theme.subtitle
        return theme.name, view, theme.color

    def roster(self, level: int) -> tuple[str, str, str, str]:
        """Select visual slots without changing the enemy roster or rules."""
        if self.fixture:
            return MIXED if level % 2 else SLIMES
        return for_level(level).roster

    @property
    def library(self) -> str:
        """Identify the prepared atlas for the stage's material set."""
        return "elevated" if self.reference else "dungeon"

    def preload(self, size: int) -> None:
        """Read the selected prepared atlas once for this scale."""
        library = self.library
        folder = ART / "reference" / library if self.reference else (
            ART / "dungeon"
        )
        if library not in self.tables:
            manifest = json.loads(
                (folder/"manifest.json").read_text(encoding="utf-8")
            )
            regions = manifest if self.reference else manifest["atlases"]
            self.tables[library] = {
                scale: {name: tuple(rect) for name, rect in table.items()}
                for scale, table in regions.items()
            }
        if (library, size) not in self.art:
            self.art[library, size] = image(folder/f"atlas{size}.png")

    def paint(self, surface: pygame.Surface, v: Viewport, entry: Stamp,
              offset: int = 0) -> None:
        """Copy a pre-sized sprite at its authored ground origin."""
        library = self.library
        rect = self.tables[library][str(v.size)][entry.key]
        sx, sy, w, h, *origin = rect
        x, y = entry.x, entry.y-offset
        if entry.anchor == "geometry":
            x, y = x+origin[0], y+origin[1]
        elif entry.anchor != "corner":
            x -= w//2
            y -= h if entry.anchor == "feet" else h//2
        surface.blit(self.art[library, v.size], (x, y), (sx, sy, w, h))

    def load(self, view: Snapshot) -> Viewport:
        """Prepare a floor bitmap and wall draw list for the stage."""
        self.reference = self.fixture or view.level == 1
        v = Viewport.fit(view.maze, self.reference)
        self.preload(v.size)
        self.viewport = v
        self.stage = view.maze, view.level
        self.ground = pygame.Surface((WIDTH, BOARD[3])).convert()
        self.ground.fill(BACKGROUND)
        self.walls.clear()
        if self.reference:
            self.prepare_reference(view, v, self.ground)
        else:
            self.prepare_legacy(view, v, self.ground)
        return v

    def prepare_reference(self, view: Snapshot, v: Viewport,
                          ground: pygame.Surface) -> None:
        """Cache floors, river terraces and contact lighting."""
        off = BOARD[1]
        rows, cols = view.maze.height, view.maze.width
        lamps = ((.30, 1.64), (.30, cols-1.64),
                 (rows-.33, 1.64), (rows-.33, cols-1.64))
        self.outside_ground(view, v, ground)
        walls, posts = self.reference_walls(view, v, ground)
        for r, masks in enumerate(view.maze.masks):
            for c, bits in enumerate(masks):
                px, py = v.point(r, c)
                variant = (r*23 ^ c*37 ^ (r+1)*(c+3)*11) % 6
                light = "shade" if bits & 9 else "base"
                if any(abs(r+.5-lr)+abs(c+.5-lc) <= .85 for lr, lc in lamps):
                    light = "lit"
                key = f"floor{variant}_{light}"
                self.paint(ground, v, Stamp(key, px, py, 0, "geometry"), off)
        for wall in walls:
            shape = "h" if wall.key == "front" else wall.key[0]
            shade = f"shade_{shape}"
            self.paint(ground, v, Stamp(shade, wall.x, wall.y, 0, "geometry"),
                       off)
        for row, col in lamps:
            px, py = v.point(row+.15, col)
            self.paint(ground, v, Stamp("torchlight", px, py, 0, "mid"), off)
        self.walls.extend(walls)
        self.walls.extend(posts)
        self.scenery(view, v, lamps)

    def outside_ground(self, view: Snapshot, v: Viewport,
                       ground: pygame.Surface) -> None:
        """Lay damp stone terraces and side channels outside the maze."""
        off = BOARD[1]
        rows, cols = view.maze.height, view.maze.width
        for c in range(-1, cols+1, 2):
            x, y = v.point(rows*.55, c+.5)
            self.paint(ground, v, Stamp("ground_halo", x, y, 0, "mid"), off)
        for row in range(-1, rows+1):
            for col in range(-1, cols+1):
                if 0 <= row < rows and 0 <= col < cols:
                    continue
                x, y = v.point(row, col)
                key = f"floor{(row*3+col*5) % 6}_shade"
                self.paint(ground, v, Stamp(key, x, y, 0, "geometry"), off)
        for stream_col in (-.93, cols+.07):
            for row in range(1, rows):
                x, y = v.point(row, stream_col)
                self.paint(ground, v, Stamp("creek", x, y, 0), off)
            x, y = v.point(rows-1.18, stream_col+.43)
            self.paint(ground, v, Stamp("waterlight", x, y, 0, "mid"), off)

    def reference_walls(self, view: Snapshot, v: Viewport,
                        ground: pygame.Surface
                        ) -> tuple[list[Stamp], list[Stamp]]:
        """Build solid joins and depth-order caps along the real walls."""
        runs = []
        joins: dict[tuple[int, int], set[str]] = {}
        vertical_starts = set()
        for (r, c), (rr, cc) in view.maze.edges:
            axis = "h" if r == rr else "v"
            if axis == "v":
                vertical_starts.add((r, c))
            for vertex in ((r, c), (rr, cc)):
                joins.setdefault(vertex, set()).add(axis)
            front = axis == "h" and r == view.maze.height
            positions = (.5,) if axis == "h" else (.25, .75)
            for i, u in enumerate(positions):
                x, y = v.point(r+(rr-r)*u, c+(cc-c)*u)
                key = "front" if front else f"{axis}{(r*3+c*7+i) % 3}"
                runs.append(Stamp(key, x, y, y, "geometry"))
                if front:
                    base = Stamp("base", x, y+8, y, "geometry")
                    self.paint(ground, v, base, BOARD[1])
        posts = []
        for (r, c), kinds in joins.items():
            if len(kinds) == 2 or ("v" in kinds
                                   and (r, c) not in vertical_starts):
                x, y = v.point(r, c)
                key = "post_front" if r == view.maze.height else "post"
                posts.append(Stamp(key, x, y, y+1, "geometry"))
        return runs, posts

    def scenery(self, view: Snapshot, v: Viewport,
                lamps: tuple[tuple[float, float], ...]) -> None:
        """Frame the dungeon with an enclosure, water and living stone."""
        rows, cols = view.maze.height, view.maze.width
        for c in range(-1, cols+1):
            x, y = v.point(-.38, c+.5)
            self.walls.append(Stamp("cliff", x, y, y, "geometry"))
        x, y = v.point(-.04, cols/2)
        self.walls.append(Stamp("gate", x, y+5, y+10, "feet"))
        for row, col in lamps:
            x, y = v.point(row, col)
            self.walls.append(Stamp("torch", x, y, y, "feet"))
        for side_col in (-.52, cols+.52):
            for r in (.46, rows+.16):
                x, y = v.point(r, side_col)
                self.walls.append(Stamp("pillar", x, y, y, "feet"))
                self.walls.append(Stamp("ivy", x+11, y+8, y+9, "feet"))
            x, y = v.point(rows-1, side_col)
            self.walls.append(Stamp("cascade", x, y, y+4, "feet"))
            for r in (1.55, 3.0, rows-2.15):
                x, y = v.point(r, side_col+.26)
                self.walls.append(Stamp("rubble", x, y, y, "feet"))
        for i in range(1, cols, 2):
            x, y = v.point(rows+.26, i+.47)
            self.walls.append(Stamp("ivy", x, y+15, y+17, "feet"))
        for r, prop_col, key in ((.21, .85, "pot"), (.19, cols-.85, "rubble"),
                                 (rows+.43, cols-2.5, "rubble")):
            x, y = v.point(r, prop_col)
            self.walls.append(Stamp(key, x, y+3, y, "feet"))

    def prepare_legacy(self, view: Snapshot, v: Viewport,
                       ground: pygame.Surface) -> None:
        """Use the pre-existing stage materials with the shared draw order."""
        index = (view.level-1) % 10
        off = BOARD[1]
        for r, row in enumerate(view.maze.masks):
            for c, bits in enumerate(row):
                x, y = v.point(r, c)
                variant = (r*43+c*71+r*c*29) % 19
                key = 2 if bits == 15 else int(variant > 8)
                self.paint(ground, v, Stamp(f"{index}_floor{key}", x, y, 0),
                           off)
        for (r, c), (end, _) in view.maze.edges:
            x, y = v.point(r, c)
            if r == end:
                self.walls.append(Stamp(f"{index}_wallh", x-2,
                                        y-round(v.size*.26), y))
            else:
                self.walls.append(Stamp(f"{index}_wallv", x-v.size//14,
                                        y-round(v.size*.24), y+v.height))

    def draw(self, screen: pygame.Surface, view: Snapshot) -> None:
        """Draw collectibles and contact shadows before walls and actors."""
        v = self.viewport
        if v is None or self.stage != (view.maze, view.level):
            v = self.load(view)
        assert self.ground is not None
        screen.blit(self.ground, (0, BOARD[1]))
        theme = for_level(view.level)
        gem = "gem" if self.reference else f"gem{theme.gem}"
        entries = self.walls.copy()
        for row, col in view.gums | view.supers:
            x, y = v.center(row, col)
            key = "relic" if (row, col) in view.supers else gem
            lift = 0
            if self.reference:
                self.paint(screen, v, Stamp("gemlight", x, y+4, 0, "mid"))
                lift = round(v.size*.13)
            entries.append(Stamp(key, x, y-lift, y, "mid"))
        self.draw_marks(screen, v, view)
        for slot, actor in enumerate((*view.enemies, view.player)):
            if actor.state is EnemyState.RESPAWNING:
                continue
            x, y = v.center(actor.row, actor.col)
            self.paint(screen, v, Stamp("shadow", x, y+4, 0, "mid"))
            if actor.state is EnemyState.FRIGHTENED and self.reference:
                self.paint(screen, v, Stamp("frost", x, y+3, 0, "mid"))
            key = self.actor_key(view, actor, slot)
            entries.append(Stamp(key, x, y+2, y, "feet"))
        for entry in sorted(entries, key=lambda stamp: stamp.depth):
            self.paint(screen, v, entry)

    def actor_key(self, view: Snapshot, actor: ActorView, slot: int) -> str:
        """Select existing static poses for the board's current material."""
        direction = tuple(Direction).index(actor.direction)
        if self.reference:
            if slot == 4:
                key = "powered" if view.power else "player"
                return f"{key}{direction}"
            name = self.roster(view.level)[slot]
            if name == "slime":
                return f"slime{slot}"
            return name if name.startswith("slime") else f"{name}{direction}"
        frame_index = int(view.time*9) % 3
        if slot == 4:
            return f"player{direction}_{frame_index}"
        skin = "_ice" if actor.state is EnemyState.FRIGHTENED else ""
        return f"{self.roster(view.level)[slot]}_{frame_index}{skin}"

    @staticmethod
    def draw_marks(screen: pygame.Surface, v: Viewport,
                   view: Snapshot) -> None:
        """Show existing Adventure warnings when the engine emits them."""
        colors = {"beam": (104, 238, 248), "charge": (251, 179, 128),
                  "curse": (223, 136, 255), "rune": (221, 150, 255),
                  "fire": (255, 138, 88), "dart": (149, 237, 200)}
        for mark in view.marks:
            color = colors.get(mark.kind, (253, 187, 132))
            for row, col in mark.cells:
                x, y = v.center(row, col)
                w, h = v.size//3, v.height//3
                if mark.active:
                    rule(screen, (x-w, y-2, w*2, 5), color)
                    rule(screen, (x-2, y-h, 5, h*2), color)
                else:
                    rule(screen, (x-4, y-2, 8, 4), color)
