"""Register the final temple artwork with the live Sunveil wall graph."""
from math import pi, sin
from random import Random

import pygame

from app.classic_themes import classic_theme
from app.enemy_art import ROSTERS, poses
from app.graphics import RGB, UI_ART, image
from app.moss_lighting import centered, ellipse
from app.moss_court import FOOTER_HEIGHT, HUD_HEIGHT, MossCourt
from app.woodland_background import WoodlandBackground
from core.engine import Snapshot
from app.wall_runs import S
from core.maze import Maze
from app.sunveil.court import ROOT, TURNS, Point, SunveilCourt, scene_image
from app.sunveil.light import draw_water
from app.sunveil.margins import extend
from app.sunveil.open_court import distribute
from app.sunveil.ornaments import decorate

# Rectangles in the playfield, excluding the HUD.
CASCADES = ((297, 55, 186, 197), (1438, 45, 187, 205),
            (0, 486, 254, 492), (1680, 560, 208, 379))


def courses(nodes: dict[Point, int]) -> dict[Point, int]:
    """Keep painted pairs intact and space matching caps and faces apart."""
    stones = distribute(nodes)
    rng = Random(864)
    for x, y in sorted(nodes, key=lambda p: (p[1], p[0])):
        mask = nodes[x, y]
        n = stones[x, y]
        if n in (15, 17, 19) and mask in TURNS:
            continue
        if n >= 28 or n in (7, 8, 12, 13):
            continue
        nearby = [stones[x+i, y+j] for i, j in
                  ((0, -1), (0, -2), (-1, 0), (-2, 0), (-1, -1))
                  if (x+i, y+j) in nodes]
        choices = [a for a in (*range(7), 16, 18, 20, *range(21, 28))
                   if all(a % 7 != b % 7 and a % 24 != b % 24
                          for b in nearby)]
        if mask & S or n in (15, 17, 19) or n not in choices:
            stones[x, y] = rng.choice(choices or list(range(7)))
    # Skip legacy inlays without changing the seeded plain courses.
    return {p: n+1 if n in (15, 17, 19) else n for p, n in stones.items()}


class TempleCourt(SunveilCourt):
    """Use one continuous floor from the north gate through the fenced walk."""

    shade_file = ROOT/"temple-contact.png"
    page_file = ROOT/'temple-stone.png'
    flow_file = ROOT/'temple-water.png'
    choose = staticmethod(courses)

    def __init__(self) -> None:
        """Start with the first campaign theme."""
        super().__init__()
        self.level = 0
        self.theme = classic_theme(1)
        self.canvas: pygame.Surface | None = None
        self.present: pygame.Surface | None = None
        self.margin: pygame.Surface | None = None
        self.select(1)

    def label(self, level: int) -> tuple[str, str, RGB]:
        """Return the configured stage title."""
        return classic_theme(level)['name'], "Elevated top-down", (
            177, 153, 101)

    def fit(self, maze: Maze, bounds: tuple[int, int], sizes: list[int],
            actors: dict[str, dict[str, list[int]]]
            ) -> tuple[int, int, int, int]:
        """Use painted registration or the responsive modular projection."""
        scene = self.theme.get('scene')
        self.hd = (scene is not None and self.settings.boundary.enabled
                   and tuple(scene['grid']) == (maze.width, maze.height))
        self.actor_scales = (tuple(scene.get('actor_scales', ()))
                             if self.hd and scene else ())
        self.sprite_pitch = (scene.get('sprite_pitch', 0)
                             if scene and self.hd else 0)
        self.new_stone = self.hd
        if scene is not None and self.hd:
            size, row, x, y = scene['fit']
            return size, row, x, y
        return MossCourt.fit(self, maze, bounds, sizes, actors)

    def select(self, level: int) -> None:
        """Resolve level data and discard presentation caches on transition."""
        if self.level == level:
            return
        self.level = level
        self.theme = classic_theme(level)
        self.tileset = self.theme['tileset']
        self.actor_set = self.theme['actors']
        self.floor_keys = tuple(self.theme['floor'])
        self.decorations = self.theme['decorations']
        self.elements = tuple(self.theme['slimes'])
        self.effects = self.theme['ambient']
        self.bounds = (0, 0)
        self.backdrop = None
        if name := self.theme.get('background'):
            self.backdrop = WoodlandBackground(UI_ART/name)

    def paint_backdrop(self, integrated: bool) -> None:
        """Keep the supplied paving at its camera registration."""
        self.paved_backdrop = self.hd
        if not self.hd:
            if self.backdrop is None:
                super().paint_backdrop(integrated)
            else:
                self.backdrop.paint(self.ground, self.settings.contain,
                                    self.settings.anchor)
            return
        scene = self.theme['scene']
        self.page_file = ROOT/scene['walls']
        self.wall_rise = scene.get('wall_rise', 31)
        clip = scene.get('wall_clip')
        self.wall_clip = pygame.Rect(clip) if clip else None
        self.shade_file = ROOT/scene['contact']
        self.plate = scene_image(ROOT/scene['background'])
        self.ground.blit(self.plate, (0, -scene.get('overscan_top', 0)))
        # Keep the approved basin highlights stationary in the ground cache.
        if 'water' in self.effects:
            self.flow = image(ROOT/scene['flow']).convert()
        if scene['basins']:
            reflection = ellipse(186, 161, (42, 148, 239), .093, True)
            splash = ellipse(99, 53, (54, 177, 229), .115, True)
            for point in scene['basins']:
                centered(self.ground, reflection, point, pygame.BLEND_RGB_ADD)
                centered(self.ground, splash, point, pygame.BLEND_RGB_ADD)
        mounts = scene['torches']
        self.torch_points = [(x-self.x, y-self.y) for x, y in mounts]

    def prepare_exterior(self, maze: Maze) -> None:
        """Seat filtered inlays on plain caps before static lighting."""
        super().prepare_exterior(maze)
        self.decorated.clear()
        self.ornaments: dict[Point, str] = {}
        style = self.theme.get('ornaments')
        if style and self.decorations:
            self.ornaments = decorate(self, style)

    def prepare(self, maze: Maze, bounds: tuple[int, int]) -> None:
        """Cache small soft stamps at the active projection's scale."""
        self.margin = None
        super().prepare(maze, bounds)
        scene = self.theme.get('scene')
        height = scene.get('gem_height', 0) if self.hd and scene else 0
        self.centered_gems = bool(height)
        if height:
            rect = self.rects['gem']
            width = round(rect[2]*height/rect[3])
            gem = self.atlas.subsurface(rect[:4])
            self.gem_sprite = pygame.transform.smoothscale(
                gem, (width, height))
            self.rects['gem'] = [0, 0, width, height, width//2, height]
        self.torch_gain = scene.get('torch_gain', 1.) if scene else 1.
        unit = self.sprite_size
        self.shine = 'glints' in self.effects and 'glints' not in self.disabled
        if 'torch' in self.effects:
            self.halo = ellipse(round(unit*.83), round(unit*.74),
                                (255, 151, 48), .16)
        self.dust = ellipse(max(2, round(unit*.024)), max(2, round(unit*.024)),
                            (255, 231, 173), .53)
        rng = Random(731)
        self.motes = [(rng.random(), rng.random(), rng.uniform(8, 14))
                      for _ in range(46 if 'dust' in self.effects else 0)]
        self.spark = self.atlas.subsurface(self.rects['glint'][:4]).copy()
        scales = self.actor_scales or (1.,)*5
        slime, brute, player = scales[0], scales[1], scales[-1]
        if self.hd and scene:
            hero = scene.get('player_scale', 1.)
            enemy = scene.get('enemy_scale', 1.)
            self.scale_characters(hero, enemy)
            player *= hero
            brute *= enemy
            slime *= enemy
        for slot, row in ROSTERS.get(self.level, {}).items():
            frames = self.actor_variants[slot][1]
            h = frames['brute00'][3]
            if row == 0:
                h = round(frames[self.elements[1]+'0'][3]*1.24)
            elif row in (2, 3):
                h = round(h*.49)
            self.actor_variants[slot] = poses(row, h)
        self.feet = {
            name: ellipse(round(unit*width), round(self.height*.12),
                          (13, 8, 6), strength)
            for name, width, strength in [('player', .22*player, .36),
                                          ('brute', .27*brute, .34)] +
            [(f'hop{i}', (.25-.012*i)*slime, .32-.054*i) for i in range(6)]
        }

    def scale_characters(self, hero: float, enemy: float) -> None:
        """Resize each pose once, keeping the ground point under its feet."""
        cache: dict[tuple[int, float], tuple[
            pygame.Surface, dict[str, list[int]]]] = {}
        for slot, (atlas, frames) in enumerate(self.actor_variants):
            factor = hero if slot == len(self.actor_variants)-1 else enemy
            if factor == 1.:
                continue
            source = id(atlas), factor
            if source not in cache:
                aw, ah = atlas.get_size()
                size = round(aw*factor)+1, round(ah*factor)+1
                scaled = pygame.Surface(size, pygame.SRCALPHA)
                poses = {}
                for key, rect in frames.items():
                    x, y, w, h, ax, ay = rect
                    left, top = round(x*factor), round(y*factor)
                    width, height = round(w*factor), round(h*factor)
                    frame = atlas.subsurface((x, y, w, h))
                    sprite = pygame.transform.smoothscale(
                        frame, (width, height))
                    scaled.blit(sprite, (left, top))
                    poses[key] = [left, top, width, height,
                                  round(ax*factor), round(ay*factor)]
                cache[source] = scaled, poses
            self.actor_variants[slot] = cache[source]

    def surround(self, screen: pygame.Surface, rect: pygame.Rect) -> None:
        """Cache the scenery outside the unchanged projection."""
        size = screen.get_size()
        if self.margin is None or self.margin.get_size() != size:
            scene = self.theme.get('scene')
            top = scene.get('overscan_top', 0) if scene else 0
            if self.hd and top:
                # Continue the canopy and roots under the native HUD.
                scale = rect.width/self.plate.get_width()
                height = round(self.plate.get_height()*scale)
                self.margin = pygame.Surface(size).convert()
                self.margin.fill((14, 19, 10))
                self.margin.blit(pygame.transform.smoothscale(
                    self.plate, (rect.width, height)),
                    (rect.x, rect.top-round(top*scale)))
            elif self.hd:
                self.margin = extend(screen, rect, self.plate, self.level == 2)
            else:
                self.margin = pygame.Surface(size).convert()
                self.margin.fill((23, 29, 32))
                if self.settings.enabled:
                    bg = self.backdrop or self.backgrounds[
                        self.settings.boundary.enabled]
                    bg.paint(self.margin, self.settings.contain,
                             self.settings.anchor)
        w, h = size
        for box in ((0, 0, w, rect.top), (0, rect.bottom, w, h-rect.bottom),
                    (0, rect.y, rect.left, rect.h),
                    (rect.right, rect.y, w-rect.right, rect.h)):
            screen.blit(self.margin, box[:2], box)

    def draw(self, screen: pygame.Surface, view: Snapshot) -> None:
        """Stage the ambient pass after the game clock has advanced."""
        self.select(view.level)
        scene = self.theme.get('scene')
        if (scene is None or not self.settings.boundary.enabled or
                tuple(scene['grid']) != (view.maze.width, view.maze.height)):
            super().draw(screen, view)
            self.surround(screen, pygame.Rect((0, HUD_HEIGHT), self.bounds))
            return
        w, h = scene['bounds']
        chrome = HUD_HEIGHT+FOOTER_HEIGHT
        if screen.get_size() == (w, h+chrome):
            super().draw(screen, view)
            self.surround(screen, pygame.Rect((0, HUD_HEIGHT), self.bounds))
            return
        if self.canvas is None or self.canvas.get_size() != (w, h+chrome):
            self.canvas = pygame.Surface((w, h+chrome)).convert()
        super().draw(self.canvas, view)
        width, height = screen.get_size()
        scale = min(width/w, (height-chrome)/h)
        size = round(w*scale), round(h*scale)
        if self.present is None or self.present.get_size() != size:
            self.present = pygame.Surface(size).convert()
        pygame.transform.smoothscale(
            self.canvas.subsurface((0, HUD_HEIGHT, w, h)), size, self.present)
        x = (width-size[0])//2
        y = HUD_HEIGHT+(height-chrome-size[1])//2
        screen.blit(self.present, (x, y))
        self.surround(screen, pygame.Rect((x, y), size))

    def atmosphere(self, dest: pygame.Surface) -> None:
        """Drift behind actors on the same pause-aware clock as pickups."""
        if not self.effects:
            return
        t = self.clock
        if (self.hd and 'water' in self.effects
                and 'water' not in self.disabled):
            scene = self.theme['scene']
            falls = tuple((x, y, w, h) for x, y, w, h in scene['water'])
            draw_water(dest, self.flow, falls, t, tuple(scene['rates']))
        if 'torch' in self.effects and self.settings.lighting.surfaces.torches:
            for i, (x, y) in enumerate(self.lamps):
                pulse = .64
                if 'torch' not in self.disabled:
                    pulse += .22*sin(4*t+2*i)+.11*sin(7.1*t+i)
                self.halo.set_alpha(round(255*pulse*self.torch_gain))
                centered(dest, self.halo, (x, y+round(.1*self.size)))
        w, h = self.bounds
        for i, (u, v, period) in enumerate(self.motes):
            phase = (t/period+v) % 1
            opacity = sin(pi*phase)**2
            if opacity < .08:
                continue
            px = u*w+self.size*.12*sin(t*.54+i)
            py = ((i*.618 % 1)*.88+.12*(1-phase))*h
            self.dust.set_alpha(round(192*opacity))
            centered(dest, self.dust, (round(px), round(py)))

    def stamp(self, dest: pygame.Surface, key: str, x: int, y: int) -> None:
        """Shade the ground before hops and sweep a glint over one facet."""
        if key == 'glint' and 'glints' in self.effects:
            return
        if ('contacts' in self.effects and key in self.feet and
                key in self.contacts):
            centered(dest, self.feet[key], (x, y))
        if self.centered_gems and key == 'gem':
            ax, ay = self.rects[key][4:]
            dest.blit(self.gem_sprite, (x-ax, y-ay))
        else:
            super().stamp(dest, key, x, y)
        if self.shine and key in ('gem', 'relic'):
            col = (x-self.x)//self.size
            row = (y-self.y)//self.height
            phase = (self.clock+col*2.17+row*3.73) % 6.7
            if phase < .53:
                f = phase/.53
                self.spark.set_alpha(round(189*sin(pi*f)**2))
                w, h = self.rects[key][2:4]
                centered(dest, self.spark, (x+round((f-.5)*w*.54),
                                            y-round(h*(.77-.16*f))))

    def prepare_lighting(self, maze: Maze) -> None:
        """Use local wall contacts without a second rectangular floor tint."""
        if not self.hd:
            super().prepare_lighting(maze)
            return
        settings = self.settings.lighting.surfaces
        floor = (self.contact_floor if settings.occlusion or
                 settings.wall_shadows else self.floor)
        self.ground.blit(floor, (self.x, self.y))
        self.prepare_stone(None)
