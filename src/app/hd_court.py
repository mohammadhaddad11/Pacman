"""Render the approved full-HD exterior with interchangeable interior stone."""
import json
import os

import pygame

from app.blender_wall_runs import BlenderWallRuns
from app.graphics import UI_ART, image
from app.moss_boundary import Entry, edge_side
from app.moss_court import MossCourt
from app.procedural_wall_runs import ProceduralWallRuns, StoneComponents
from app.source_stone_runs import SourceStoneRuns
from app.wall_runs import AtlasPart, AtlasRuns, WallRuns
from core.maze import Maze


class FullHDCourt(MossCourt):
    """Select the approved composition only at its calibrated native size."""

    def fit(self, maze: Maze, bounds: tuple[int, int], sizes: list[int],
            actors: dict[str, dict[str, list[int]]]
            ) -> tuple[int, int, int, int]:
        """Apply the approved full-HD ground registration."""
        self.hd = (bounds == (1920, 978)
                   and (maze.width, maze.height) == (11, 7)
                   and self.settings.boundary.enabled)
        original = os.getenv("RELIC_ORIGINAL_INTERIOR") == "1"
        self.new_stone = self.hd and not original
        if not self.hd:
            return super().fit(maze, bounds, sizes, actors)
        scene = json.loads((UI_ART/"court-hd.json").read_text())
        self.torch_points = scene["lights"]
        size, row, x, y = scene["fit"]
        return size, row, x, y

    def paint_backdrop(self, integrated: bool) -> None:
        """Blit the approved modular surround at its baked registration."""
        if self.hd:
            self.ground.blit(image(UI_ART/"court-hd-surround.png"), (0, 0))
        else:
            super().paint_backdrop(integrated)

    def prepare_exterior(self, maze: Maze) -> None:
        """Register lighting and select one socket per existing wall node."""
        if not self.hd:
            super().prepare_exterior(maze)
            return
        self.lamps.extend((self.x+x, self.y+y) for x, y in self.torch_points)
        if not self.new_stone:
            return
        option = os.getenv("RELIC_SOURCE_STONE_PREVIEW")
        previews = {"1": "source-stone-review", "0.60": "source-stone-060",
                    "0.65": "source-stone-065"}
        preview = option is not None and option in previews
        blender = (os.getenv("RELIC_BLENDER_WALL_PREVIEW") == "1"
                   and (UI_ART/"blender-wall-preview.png").is_file()
                   and (UI_ART/"blender-wall-preview.json").is_file())
        atlas = ("blender-wall-preview" if blender else
                 previews.get(option or "", "wall-runs124"))
        material = UI_ART/"procedural-wall-review.png"
        procedural = (os.getenv("RELIC_PROCEDURAL_WALL_PREVIEW") == "1"
                      and material.is_file())
        shadows = image(UI_ART/"court-contact124.png")
        self.contact_floor = self.floor.copy()
        field = pygame.Rect(self.x, self.y, maze.width*self.size,
                            maze.height*self.height)
        nodes: list[Entry] = []
        for depth, key, x, y in self.scenery:
            if not key.startswith("wall"):
                continue
            mask = int(key[4:])
            self.join_field(nodes, field, depth, x, y, key)
            area = (mask % 8*124, mask//8*74, 124, 74)
            self.contact_floor.blit(shadows, (x-self.x-62, y-self.y-37), area)
        edges = {((c, r), (cc, rr)) for (r, c), (rr, cc) in maze.edges
                 if edge_side(((r, c), (rr, cc)), maze) is None}
        runs: WallRuns[AtlasPart]
        if procedural:
            components = None
            varied = os.getenv("RELIC_VARIED_CAPSTONE_PREVIEW") == "1"
            page = UI_ART / ("procedural-wall-varied.png" if varied else
                             "procedural-wall-components.png")
            data = page.with_suffix(".json")
            if (os.getenv("RELIC_BLENDER_COMPONENT_PREVIEW") == "1"
                    and page.is_file() and data.is_file()):
                components = StoneComponents(image(page), json.loads(
                    data.read_text(encoding="utf-8")), varied)
            mixer = ProceduralWallRuns(edges, (self.x, self.y), field,
                                       image(material), components)
            mixer.layout()
            self.interior = mixer.atlas
            runs = mixer
        else:
            catalog = json.loads((UI_ART/f"{atlas}.json").read_text())
            renderer = BlenderWallRuns if blender else (
                SourceStoneRuns if preview else AtlasRuns)
            runs = renderer(edges, (self.x, self.y), catalog)
            runs.layout()
            self.interior = image(UI_ART/f"{atlas}.png")
        for i, stamp in enumerate(runs.stamps):
            x, y = stamp.position
            part = stamp.image
            cut = field.clip((x, y, part.width, part.height))
            if cut:
                name = f"wall_stone{i}"
                self.rects[name] = [part.x+cut.x-x, part.y+cut.y-y,
                                    cut.w, cut.h, 0, 0]
                depth = (stamp.depth-self.y)/self.height
                nodes.append((depth, name, cut.x, cut.y))
        self.scenery = nodes

    def join_field(self, nodes: list[Entry], field: pygame.Rect,
                   depth: float, x: int, y: int, previous: str) -> None:
        """Keep the approved exterior pixels at an interior wall attachment."""

        def section(key: str, region: pygame.Rect) -> None:
            sx, sy, w, h, ax, ay = self.rects[key]
            full = pygame.Rect(x-ax, y-ay, w, h)
            cut = full.clip(region)
            if not cut:
                return
            if cut == full:
                nodes.append((depth, key, x, y))
                return
            label = f"{key}_{x}_{y}_{cut.x}_{cut.y}"
            self.rects[label] = [sx+cut.x-full.x, sy+cut.y-full.y,
                                 cut.w, cut.h, x-cut.x, y-cut.y]
            nodes.append((depth, label, x, y))

        # The north/south ends previously projected onto the adjacent facade.
        # Preserve each old sliver outside the floor at its original depth.
        if y == field.top:
            section(previous, pygame.Rect(0, 0, self.bounds[0], y))
        if y == field.bottom:
            section(previous, pygame.Rect(0, y, self.bounds[0],
                                          self.bounds[1]-y))
        if x == field.left:
            section(previous, pygame.Rect(0, field.y, x, field.h))
        if x == field.right:
            section(previous, pygame.Rect(x, field.y, self.bounds[0]-x,
                                          field.h))

    def prepare_lighting(self, maze: Maze) -> None:
        """Use the socket footprint when contact shading is enabled."""
        floor = self.floor
        if self.new_stone and self.settings.lighting.surfaces.occlusion:
            self.floor = self.contact_floor
        try:
            super().prepare_lighting(maze)
        finally:
            self.floor = floor

    def scenery_atlas(self, key: str) -> pygame.Surface:
        """Route interior stone through the existing depth-sorted blitter."""
        if key.startswith("wall_stone"):
            return self.interior
        return super().scenery_atlas(key)
