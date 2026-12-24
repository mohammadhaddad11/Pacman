"""Render the approved Moss Court kit on one live Classic maze."""
from collections import defaultdict
import json
from random import Random

import pygame

from app.graphics import RGB, UI_ART, WIDTH, image
from core.engine import ActorView, EnemyState, Snapshot
from core.maze import Cell, Direction, Maze

Entry = tuple[float, str, int, int]
FACING = {Direction.UP: 3, Direction.DOWN: 0,
          Direction.LEFT: 1, Direction.RIGHT: 2}


class MossCourt:
    """Translate immutable engine snapshots into ground-sorted sprite blits."""

    def __init__(self) -> None:
        """Defer loading the atlas until the approved level is displayed."""
        self.maze: Maze | None = None
        self.scenery: list[Entry] = []
        self.lamps: list[tuple[int, int]] = []
        self.rects: dict[str, list[int]] = {}

    def label(self, level: int) -> tuple[str, str, RGB]:
        """Identify the review level in the normal Classic HUD."""
        return "Moss Court", "Elevated top-down", (177, 153, 101)

    def point(self, row: float, col: float) -> tuple[int, int]:
        """Project an unrotated ground coordinate in the board panel."""
        return self.x+round(col*self.size), self.y+round(row*self.height)

    def stamp(self, dest: pygame.Surface, key: str, x: int, y: int) -> None:
        """Copy the pre-scaled bitmap about its registered anchor."""
        sx, sy, w, h, ax, ay = self.rects[key]
        dest.blit(self.atlas, (x-ax, y-ay), (sx, sy, w, h))

    def prepare(self, maze: Maze) -> None:
        """Bake paving and derive wall sockets from the live maze."""
        self.size = max(s for s in range(32, 113, 8)
                        if s*(maze.width+.55) <= 1050 and
                        round(s*86/144)*maze.height+s*1.15 <= 518)
        self.height = round(self.size*86/144)
        self.x = (WIDTH-maze.width*self.size)//2
        self.y = (536-maze.height*self.height)//2+round(.42*self.size)
        self.atlas = image(UI_ART / f"moss{self.size}.png")
        self.rects = json.loads((UI_ART / "moss.json").read_text("utf-8"))[
            str(self.size)]
        self.ground = pygame.Surface((WIDTH, 536)).convert()
        self.ground.fill((23, 29, 32))
        self.frame = self.ground.copy()
        rng = Random(712)
        for r in range(maze.height):
            offset = rng.randrange(self.size)
            previous = -1
            for c in range(maze.width+1):
                weights = [4., 2., 3. if r in (0, maze.height-1) else 1., 2.]
                if previous >= 0:
                    weights[previous] *= .18
                previous = rng.choices(range(4), weights)[0]
                x, y = self.point(r, c)
                self.stamp(self.ground, f"floor{previous}", x-offset, y)
        for x, w in ((0, self.x), (self.x+maze.width*self.size, self.x+1)):
            self.ground.fill((23, 29, 32), (x, 0, w, 536))
        sockets: dict[Cell, int] = defaultdict(int)
        self.scenery.clear()
        self.lamps.clear()
        for (r, c), (rr, cc) in maze.edges:
            horizontal = r == rr
            sockets[r, c] |= 2 if horizontal else 4
            sockets[rr, cc] |= 8 if horizontal else 1
            x, y = self.point((r+rr)/2, (c+cc)/2)
            self.stamp(self.ground, "sole", x, y+self.height//4)
        for (r, c), mask in sorted(sockets.items()):
            x, y = self.point(r, c)
            self.scenery.append((r, f"wall{mask}", x, y))
            if (r*7+c*11) % 9 == 0 and mask & 10:
                self.scenery.append((r+.013, f"leaf{(r+c) % 8}", x, y+2))
        for c in (1, maze.width-1):
            for r in (0, maze.height):
                x, y = self.point(r, c)
                self.scenery.append((r+.02, "fire", x, y+2))
                self.lamps.append((x, y-round(self.size*.30)))
        x, y = self.point(0, maze.width/2)
        self.scenery.append((.012, "arch", x, y))
        for side in (-1, 1):
            self.lamps.append((x+round(side*self.size*.45), y-self.height//2))
        for r, c in ((0, 0), (0, maze.width),
                     (maze.height, 0), (maze.height, maze.width)):
            x, y = self.point(r, c)
            self.scenery.append((r+.01, "ivy", x, y+2))
        self.maze = maze

    @staticmethod
    def pose(actor: ActorView) -> str:
        """Choose direction and stride from interpolated displacement."""
        phase = (actor.row+actor.col) % 1
        return f"{FACING[actor.direction]}{int(.18 < phase < .82)}"

    def draw(self, screen: pygame.Surface, view: Snapshot) -> None:
        """Draw moving characters and remaining pickups from the live level."""
        if self.maze is not view.maze:
            self.prepare(view.maze)
        self.frame.blit(self.ground, (0, 0))
        entries = self.scenery.copy()
        for row, col in view.gums | view.supers:
            x, y = self.point(row+.5, col+.5)
            key = "relic" if (row, col) in view.supers else "gem"
            entries.append((row+.5, key, x, y-self.height//12))
        for slot, actor in enumerate((*view.enemies, view.player)):
            if actor.state is EnemyState.RESPAWNING:
                continue
            depth = actor.row+.5
            x, y = self.point(depth, actor.col+.5)
            pose = self.pose(actor)
            if slot == len(view.enemies):
                key = f"player{1 if view.power else 2}{pose}"
            elif slot % 2:
                key = "brute"+pose
            else:
                key = "slime"
            self.stamp(self.frame, "sole", x, y+self.height//8)
            if actor.state is EnemyState.FRIGHTENED:
                entries.append((depth-.001, "fright", x, y))
            entries.append((depth, key, x, y))
        for _, key, x, y in sorted(entries, key=lambda e: e[0]):
            self.stamp(self.frame, key, x, y)
        for x, y in self.lamps:
            self.stamp(self.frame, "light", x, y)
        screen.blit(self.frame, (0, 148))
