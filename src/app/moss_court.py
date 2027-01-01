"""Render the approved Moss Court kit on one live Classic maze."""
from collections import defaultdict
from dataclasses import replace
from functools import lru_cache
import json
from math import sin
from time import monotonic
from random import Random

import pygame

from app.graphics import RGB, UI_ART, image
from app.moss_boundary import (
    BACKGROUND, BoundaryKit, BoundarySettings, Entry, edge_side,
)
from app.moss_lighting import (
    ambient_shade, centered, contact_stamps, ellipse, wall_shadow,
)
from app.visual_settings import SurfaceLighting, VisualSettings
from app.woodland_background import WoodlandBackground
from app.moss_animation import (
    ELEMENTS, HOP_FRAMES, Particles, breathe, hop,
)
from core.config import Config
from app.vision import draw_vision
from core.engine import ActorView, EnemyState, Phase, Snapshot
from core.maze import Cell, Direction, Maze

# Only immutable sprite pages are shared. Never cache composed boards.
atlas_image = lru_cache(maxsize=8)(image)
MIN_COURT = (960, 600)
HUD_HEIGHT = 68
FOOTER_HEIGHT = 34
LightKey = tuple[Maze, tuple[int, int], tuple[int, ...],
                 SurfaceLighting, BoundarySettings]


def board_fit(maze: Maze, bounds: tuple[int, int],
              sizes: list[int],
              actors: dict[str, dict[str, list[int]]] | None = None,
              shift: tuple[int, int] = (0, 0),
              ) -> tuple[int, int, int, int]:
    """Choose the largest baked scale including the full outer wall trim."""
    w, h = bounds
    for size in sorted(sizes, reverse=True):
        row = round(size*86/144)
        top = round(size*1.30)+4
        bottom = round(size*.70)+5
        side = round(size*1.02)+4
        if actors:
            for _, _, sw, sh, ax, ay in actors[str(size)].values():
                side = max(side, max(ax, sw-ax)-size//2+4)
                top = max(top, ay-row//2+round(size*.128)+4)
                bottom = max(bottom, sh-ay-row//2+4)
        width = maze.width*size
        height = maze.height*row
        if width+2*side <= w and top+height+bottom <= h:
            x, y = (w-width)//2, top+(h-top-bottom-height)//2
            dx = max(side-x, min(w-width-side-x, shift[0]))
            dy = max(top-y, min(h-height-bottom-y, shift[1]))
            return size, row, x+dx, y+dy
    raise ValueError("Window too small for the full Moss Court maze.")


FACING = {Direction.UP: 3, Direction.DOWN: 0,
          Direction.LEFT: 1, Direction.RIGHT: 2}


class MossCourt:
    """Translate immutable engine snapshots into ground-sorted sprite blits."""

    paved_backdrop = False
    actor_scales: tuple[float, ...] = ()
    sight_config: Config | None = None
    centered_gems = False
    sprite_pitch = 0
    tileset = "moss"
    actor_set = "moss-actors"
    floor_keys: tuple[str, ...] = ("floor0", "floor1", "floor2", "floor3")
    decorations = True
    lit_floor: pygame.Surface

    def __init__(self) -> None:
        """Defer loading the atlas until the approved level is displayed."""
        settings = json.loads((UI_ART / "moss_review.json").read_text("utf-8"))
        self.elements = tuple(settings["slimes"])
        if len(self.elements) != 2 or not set(self.elements) <= set(ELEMENTS):
            raise ValueError("Moss Court requires two valid slime variants.")
        self.disabled = set(settings["disabled_effects"])
        self.particles = Particles(self.disabled)
        self.maze: Maze | None = None
        self.bounds = (0, 0)
        self.scenery: list[Entry] = []
        self.lamps: list[tuple[int, int]] = []
        self.rects: dict[str, list[int]] = {}
        self.actors: dict[str, list[int]] = {}
        self.settings = VisualSettings()
        self.lighting = self.settings.lighting
        self.contacts: dict[str, pygame.Surface] = {}
        self.lit_stone: dict[tuple[str, int, int], pygame.Surface] = {}
        self.decorated: dict[tuple[str, int, int], pygame.Surface] = {}
        self.light_key: LightKey | None = None
        self.backgrounds: dict[bool, WoodlandBackground] = {}
        self.boundary: BoundaryKit | None = None
        self.actor_variants: list[tuple[pygame.Surface,
                                        dict[str, list[int]]]] = []

    def apply_visuals(self, settings: VisualSettings) -> None:
        """Invalidate only presentation caches for a live edit."""
        previous = self.settings
        self.settings = settings
        if any(getattr(previous, name) != getattr(settings, name)
               for name in ("enabled", "contain", "anchor", "actors",
                            "margins", "boundary")):
            self.bounds = (0, 0)

    def label(self, level: int) -> tuple[str, str, RGB]:
        """Identify the review level in the normal Classic HUD."""
        return "Moss Court", "Elevated top-down", (177, 153, 101)

    def point(self, row: float, col: float) -> tuple[int, int]:
        """Project an unrotated ground coordinate in the board panel."""
        return self.x+round(col*self.size), self.y+round(row*self.height)

    def floor_bottom(self, screen: pygame.Surface, maze: Maze) -> int:
        """Return the lower maze edge in the presented court coordinates."""
        w, h = self.bounds
        available = screen.get_height()-HUD_HEIGHT-FOOTER_HEIGHT
        scale = min(screen.get_width()/w, available/h)
        offset = HUD_HEIGHT+(available-round(h*scale))//2
        return offset+round((self.y+maze.height*self.height)*scale)

    def stamp(self, dest: pygame.Surface, key: str, x: int, y: int) -> None:
        """Copy the pre-scaled bitmap about its registered anchor."""
        if (effect := self.contacts.get(key)) is not None:
            centered(dest, effect, (x, y))
            return
        if (stone := self.lit_stone.get((key, x, y))) is not None:
            dest.blit(stone, (x-self.rects[key][4], y-self.rects[key][5]))
            return
        slot, sep, frame = key.partition(":")
        if sep:
            atlas, rects = self.actor_variants[int(slot)]
            sx, sy, w, h, ax, ay = rects[frame]
        elif key in self.actors:
            sx, sy, w, h, ax, ay = self.actors[key]
            atlas = self.actor_atlas
        else:
            sx, sy, w, h, ax, ay = self.rects[key]
            atlas = self.scenery_atlas(key)
        dest.blit(atlas, (x-ax, y-ay), (sx, sy, w, h))

    def scenery_atlas(self, key: str) -> pygame.Surface:
        """Select the existing atlas or the prepared boundary material page."""
        if key.startswith("boundary_") and self.boundary is not None:
            return self.boundary.atlas
        return self.atlas

    def fit(self, maze: Maze, bounds: tuple[int, int], sizes: list[int],
            actors: dict[str, dict[str, list[int]]]
            ) -> tuple[int, int, int, int]:
        """Select a native projection for the active composition."""
        return board_fit(maze, bounds, sizes, actors, self.settings.margins)

    def prepare(self, maze: Maze, bounds: tuple[int, int]) -> None:
        """Fit the whole playfield and rebuild only presentation caches."""
        tileset = UI_ART / f"{self.tileset}.json"
        tables = json.loads(tileset.read_text("utf-8"))
        sizes = list(map(int, tables))
        metadata = UI_ART / f"{self.actor_set}.json"
        actors = json.loads(metadata.read_text("utf-8"))
        size, row, x, y = self.fit(maze, bounds, sizes, actors)
        self.size, self.height, self.x, self.y = size, row, x, y
        size = self.sprite_pitch or size
        self.sprite_size = size
        self.actor_atlas = atlas_image(UI_ART / f"{self.actor_set}{size}.png")
        self.actors = actors[str(size)]
        self.bounds = bounds
        self.prepare_variants(maze, actors)
        self.atlas = atlas_image(UI_ART / f"{self.tileset}{size}.png")
        self.rects = tables[str(size)]
        self.ground = pygame.Surface(bounds).convert()
        if self.maze is not maze:
            self.particles = Particles(self.disabled)
            self.idle_start = monotonic()
            self.clock = 0.
            self.was_started = False
        self.ground.fill((23, 29, 32))
        integrated = self.settings.boundary.enabled
        self.paint_backdrop(integrated)
        self.frame = self.ground.copy()
        rng = Random(712)
        for r in range(0 if self.paved_backdrop else maze.height):
            offset = rng.randrange(self.size)
            previous = -1
            for c in range(maze.width+1):
                weights = [4., 2., 3. if r in (0, maze.height-1) else 1., 2.]
                if previous >= 0:
                    weights[previous] *= .18
                previous = rng.choices(range(4), weights)[0]
                x, y = self.point(r, c)
                tile = self.floor_keys[previous]
                ax, ay, tile_w, tile_h, _, _ = self.rects[tile]
                x -= offset
                left = max(x, self.x)
                right = min(x+tile_w, self.x+maze.width*self.size)
                if right > left:
                    region = (ax+left-x, ay, right-left, tile_h)
                    self.ground.blit(self.atlas, (left, y), region)
        self.floor = self.ground.subsurface(
            (self.x, self.y, maze.width*self.size, maze.height*self.height)
        ).copy()
        sockets: dict[Cell, int] = defaultdict(int)
        self.scenery.clear()
        self.lamps.clear()
        for edge in maze.edges:
            if integrated and edge_side(edge, maze) is not None:
                continue
            (r, c), (rr, cc) = edge
            horizontal = r == rr
            sockets[r, c] |= 2 if horizontal else 4
            sockets[rr, cc] |= 8 if horizontal else 1
        for (r, c), mask in sorted(sockets.items()):
            x, y = self.point(r, c)
            self.scenery.append((r, f"wall{mask}", x, y))
            if self.decorations and (r*7+c*11) % 9 == 0 and mask & 10:
                self.scenery.append((r+.013, f"leaf{(r+c) % 8}", x, y+2))
        self.prepare_exterior(maze)
        self.maze = maze
        self.prepare_lighting(maze)
        self.contacts = contact_stamps(self.sprite_size, self.height,
                                       self.settings.lighting)
        self.lighting = self.settings.lighting

    def paint_backdrop(self, integrated: bool) -> None:
        """Paint the cached surroundings before laying the floor."""
        if self.settings.enabled:
            if integrated not in self.backgrounds:
                self.backgrounds[integrated] = (WoodlandBackground(BACKGROUND)
                                                if integrated
                                                else WoodlandBackground())
            self.backgrounds[integrated].paint(
                self.ground, self.settings.contain, self.settings.anchor
            )

    def prepare_exterior(self, maze: Maze) -> None:
        """Register the selected perimeter, one entrance, and corner posts."""
        settings = self.settings.boundary
        integrated = settings.enabled
        x, y = self.point(0, maze.width/2)
        if integrated:
            if self.boundary is None:
                self.boundary = BoundaryKit()
            kit = self.boundary
            kit.load(self.size)
            self.rects.update(kit.rects)
            modules = kit.perimeter(maze, self.point, settings)
            self.scenery.extend(modules)
            for _, name, x, y in modules:
                if name == "boundary_torch":
                    self.lamps.append((x, y-round(self.size*.32)))
            return
        else:
            self.scenery.append((.012, "arch", x, y))
            for side in (-1, 1):
                self.lamps.append((x+round(side*self.size*.45),
                                   y-self.height//2))
        for c in (1, maze.width-1):
            for r in (0, maze.height):
                x, y = self.point(r, c)
                low = integrated and r == maze.height
                foot = y+round(self.size*.15) if low else y+2
                depth = r-.52 if low else r+.02
                self.scenery.append((depth, "fire", x, foot))
                self.lamps.append((x, foot-round(self.size*.30)-2))
        for r, c in ((0, 0), (0, maze.width),
                     (maze.height, 0), (maze.height, maze.width)):
            x, y = self.point(r, c)
            depth = r-.51 if integrated and r == maze.height else r+.01
            self.scenery.append((depth, "ivy", x, y+2))

    def prepare_lighting(self, maze: Maze) -> None:
        """Bake floor shading and light the wall and entrance sprites."""
        settings = self.settings.lighting.surfaces
        key = (maze, self.bounds, (self.x, self.y, self.size, self.height),
               settings, self.settings.boundary)
        if key == self.light_key:
            self.ground.blit(self.lit_floor, (self.x, self.y))
            return
        floor = self.floor.copy()
        ambient_shade(floor, settings)
        if settings.wall_shadows or settings.occlusion:
            horizontal = wall_shadow(self.size, self.height, True, settings)
            vertical = wall_shadow(self.height, self.height, False, settings)
            for (r, c), (rr, cc) in maze.edges:
                x, y = self.point((r+rr)/2, (c+cc)/2)
                bitmap = horizontal if r == rr else vertical
                centered(floor, bitmap, (x-self.x, y-self.y))
        wall_light = None
        if settings.torches and settings.torch_intensity:
            rx = round(self.size*settings.torch_radius)
            ry = round(self.height*settings.torch_radius)
            light = ellipse(rx, ry, settings.torch_color,
                            settings.torch_intensity, additive=True)
            wall_light = ellipse(rx, round(ry*1.1), settings.torch_color,
                                 settings.torch_intensity*.86, additive=True)
            for x, y in self.lamps:
                centered(floor, light, (x-self.x, y-self.y+self.height//2),
                         pygame.BLEND_RGB_ADD)
        self.ground.blit(floor, (self.x, self.y))
        self.prepare_stone(wall_light)
        self.lit_floor = floor
        self.light_key = key

    def prepare_stone(self, light: pygame.Surface | None) -> None:
        """Retain the original alpha silhouettes while lighting the stone."""
        settings = self.settings.lighting.surfaces
        self.lit_stone.clear()
        shaded = settings.ambient and settings.brightness < 1
        if light is None and not shaded:
            self.lit_stone.update(self.decorated)
            return
        bases: dict[str, pygame.Surface] = {}
        lights = []
        if light is not None:
            for x, y in self.lamps:
                lights.append((x, y, light.get_rect(center=(x, y))))
        for _, key, x, y in self.scenery:
            if not key.startswith(("wall", "boundary_")) and key != "arch":
                continue
            sx, sy, w, h, ax, ay = self.rects[key]
            variant = self.decorated.get((key, x, y))
            if variant is not None:
                bitmap = variant.copy()
                ambient_shade(bitmap, settings)
            else:
                if key not in bases:
                    atlas = self.scenery_atlas(key)
                    bases[key] = atlas.subsurface((sx, sy, w, h)).copy()
                    ambient_shade(bases[key], settings)
                bitmap = bases[key]
            if light is not None and not key.startswith("boundary_gate"):
                target = pygame.Rect(x-ax, y-ay, w, h)
                hits = [(lx, ly) for lx, ly, rect in lights
                        if target.colliderect(rect)]
                if hits:
                    bitmap = bitmap.copy()
                    for lx, ly in hits:
                        centered(bitmap, light, (lx-target.x, ly-target.y),
                                 pygame.BLEND_RGB_ADD)
            self.lit_stone[key, x, y] = bitmap

    def prepare_variants(self, maze: Maze,
                         tables: dict[str, dict[str, list[int]]]) -> None:
        """Choose safe pre-baked actor variants without resizing the maze."""
        w, h = self.bounds
        floor_w = maze.width*self.size
        floor_h = maze.height*self.height
        cache = {self.sprite_size: self.actor_atlas}
        self.actor_variants.clear()

        def fits(table: dict[str, list[int]]) -> bool:
            for _, _, sw, sh, ax, ay in table.values():
                half = self.size//2
                row = self.height//2
                if any((ax > self.x+half,
                        sw-ax > w-self.x-floor_w+half,
                        ay+round(self.sprite_size*.128) > self.y+row,
                        sh-ay > h-self.y-floor_h+row)):
                    return False
            return True

        for factor in self.actor_scales or self.settings.actors:
            sizes = sorted(map(int, tables),
                           key=lambda size: abs(size-self.sprite_size*factor))
            size = next((s for s in sizes if fits(tables[str(s)])), self.size)
            if size not in cache:
                path = UI_ART / f"{self.actor_set}{size}.png"
                cache[size] = atlas_image(path)
            self.actor_variants.append((cache[size], tables[str(size)]))

    @staticmethod
    def pose(actor: ActorView) -> str:
        """Choose direction and stride from interpolated displacement."""
        phase = (actor.row+actor.col) % 1
        return f"{FACING[actor.direction]}{int(.18 < phase < .82)}"

    def atmosphere(self, dest: pygame.Surface) -> None:
        """Allow themed floor effects before pickup occlusion."""

    def draw(self, screen: pygame.Surface, view: Snapshot) -> None:
        """Draw moving characters and remaining pickups from the live level."""
        width, height = screen.get_size()
        bounds = width, height-HUD_HEIGHT-FOOTER_HEIGHT
        if self.maze is not view.maze or self.bounds != bounds:
            self.prepare(view.maze, bounds)
        elif self.settings.lighting != self.lighting:
            lighting = self.settings.lighting
            if lighting.surfaces != self.lighting.surfaces:
                self.prepare_lighting(view.maze)
            if replace(self.lighting, surfaces=lighting.surfaces) != lighting:
                self.contacts = contact_stamps(self.sprite_size, self.height,
                                               lighting)
            self.lighting = lighting
        self.frame.blit(self.ground, (0, 0))
        if view.started != self.was_started:
            self.particles = Particles(self.disabled)
            self.was_started = view.started
            self.idle_start = monotonic()
        if view.phase is Phase.PLAY:
            elapsed = monotonic()-self.idle_start
            self.clock = view.time if view.started else elapsed
        t = self.clock
        self.particles.expire(t)
        self.atmosphere(self.frame)
        if self.sight_config:
            draw_vision(self.frame, view, self.sight_config,
                        self.x, self.y, self.size, self.height)
        entries = []
        for d, key, x, y in self.scenery:
            if key in ("fire", "boundary_torch") and (
                    "torch" not in self.disabled):
                key += str(self.flicker(t, x))
            elif key.startswith("leaf") and "plants" not in self.disabled:
                x += round(.012*self.size*sin(t*1.7+x*.03))
            entries.append((d, key, x, y))
        # Only nearby pickups need to move below the enemy layer.
        enemies = [e for e in view.enemies
                   if e.state is not EnemyState.RESPAWNING]
        covered: list[tuple[float, str, int, int]] = []
        for row, col in view.gums | view.supers:
            nearby = any(abs(e.row-row) < 1 and abs(e.col-col) < 1
                         for e in enemies)
            pickups = covered if nearby else entries
            x, y = self.point(row+.5, col+.5)
            key = "relic" if (row, col) in view.supers else "gem"
            lift = self.height//12
            pos = row*19+col*31
            if "float" not in self.disabled:
                lift += round(.031*self.size*sin(t*2.7+pos))
            if self.centered_gems:
                # Center the pickup between the front lip and next cap.
                y -= round(self.height*.04)
                lift = -self.rects[key][3]//2
                if "float" not in self.disabled:
                    lift += round(sin(t*2.7+pos))
            if "gem_shadow" in self.contacts:
                pickups.append((row+.498, "gem_shadow", x, y+1))
            halo = f"{key}_halo"
            if halo in self.contacts:
                pickups.append((row+.499, halo, x, y-lift-self.height//6))
            pickups.append((row+.5, key, x, y-lift))
            if ("glints" not in self.disabled and
                    (t+pos*.617) % 6.7 < .17):
                pickups.append((row+.501, "glint", x+2,
                                y-lift-self.size//5))
        if covered:
            # Transparent feet and hopping sprites leave the floor exposed.
            # Clip only the pickup layer at each moving ground contact.
            patches = []
            width = self.sprite_size//2
            height = max(self.height//3, self.rects["relic"][3]//2+4)
            for enemy in enemies:
                x, y = self.point(enemy.row+.5, enemy.col+.5)
                top = height if self.centered_gems else self.height
                area = pygame.Rect(x-width//2, y-top, width, top+height)
                area = area.clip(self.frame.get_rect())
                patches.append((self.frame.subsurface(area).copy(), area))
            for _, key, x, y in sorted(covered, key=lambda e: e[0]):
                self.stamp(self.frame, key, x, y)
            for patch, area in patches:
                self.frame.blit(patch, area)
        for slot, actor in enumerate((*view.enemies, view.player)):
            if actor.state is EnemyState.RESPAWNING:
                continue
            depth = actor.row+.5
            x, y = self.point(depth, actor.col+.5)
            pose = self.pose(actor)
            shadow_y = y
            if slot == len(view.enemies):
                shadow = "player"
                key = f"player{1 if view.power else 2}{pose}"
            elif "turn00" in self.actor_variants[slot][1]:
                flying = view.level == 2 and slot != 1
                shadow = "brute" if slot % 2 else "hop0"
                if flying:
                    rate = 4 if slot == 3 else 10
                    wave = sin(t*rate+slot)
                    pose = pose[0]+str(int(wave > 0))
                    y -= round(self.sprite_size*(.11+.035*wave))
                elif slot == 2:
                    phase = (actor.row+actor.col) % 1
                    y -= round(self.sprite_size*.128*hop(phase))
                else:
                    y -= round(self.sprite_size*.024 *
                               abs(sin((actor.row+actor.col)*6.283)))
                key = "turn"+pose
            elif slot % 2:
                shadow = "brute"
                key = "brute"+pose
            else:
                element = self.elements[slot//2]
                old = self.particles.last.get(slot)
                moving = (view.started and "FREEZE" not in view.cheats and
                          (old is None or old[0] == t or
                           abs(old[1]-depth)+abs(old[2]-actor.col-.5) > 1e-6))
                dr, dc, _, _ = actor.direction.value
                phase = (actor.row*dr+actor.col*dc+.042*slot) % 1
                self.particles.advance(slot, element, t, depth, actor.col+.5,
                                       phase, moving)
                hop_height = hop(phase) if moving else 0.
                index = (int(phase*HOP_FRAMES) if moving else
                         HOP_FRAMES+breathe(t, slot))
                key = element+str(index)
                shadow = f"hop{round(5*hop_height)}"
                if element+"_glow" not in self.disabled:
                    glow = int((1+sin(t*4.2+slot))*1.49)
                    entries.append((depth-.003, f"{element}_glow{glow}", x, y))
                y -= round(hop_height*self.sprite_size*.128)
            if shadow in self.contacts:
                entries.append((depth-.004, shadow, x, shadow_y))
            if actor.state is EnemyState.FRIGHTENED:
                foot = self.point(depth, 0)[1]
                entries.append((depth-.001, "fright", x, foot))
            entries.append((depth, f"{slot}:{key}", x, y))
        for key, r, c, rise in self.particles.samples(t):
            x, y = self.point(r, c)
            entries.append((r+.025, key, x, y-round(rise*self.sprite_size)))
        for _, key, x, y in sorted(entries, key=lambda e: e[0]):
            self.stamp(self.frame, key, x, y)
        screen.blit(self.frame, (0, HUD_HEIGHT))

    @staticmethod
    def flicker(t: float, x: int) -> int:
        """Mix two slow waves to vary warm brightness without strobing."""
        return round(1.5+.85*sin(t*6+x)+.62*sin(t*9.1+x*.7))
