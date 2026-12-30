"""Plan exact native component sizes and pack the rendered preview page."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402
import app.procedural_wall_runs as geometry  # noqa: E402
from app.graphics import UI_ART, image  # noqa: E402
from app.moss_boundary import edge_side  # noqa: E402
from app.procedural_wall_runs import (  # noqa: E402
    ComponentKey, ProceduralWallRuns, component_key, in_component_sample,
)
from core.config import load  # noqa: E402
from core.engine import Engine  # noqa: E402
from core.maze_adapter import ExternalMaze  # noqa: E402

FRAME = 104
ATLAS = UI_ART / 'procedural-wall-varied'
REQUESTS = 'requests.json'


class Plan(ProceduralWallRuns):
    """Use the production component allocation to plan the sample bake."""

    keys: set[ComponentKey]

    @property
    def varied_caps(self) -> bool:
        """Plan the varied layout before its atlas exists."""
        return True

    def component(self, rect: pygame.Rect, kind: int, phase: int,
                  depth: int) -> bool:
        """Record each requested part without applying the new art."""
        if in_component_sample(rect, depth, self.origin):
            self.keys.add(component_key(rect, kind, phase))
            return True
        return False


def plan(folder: Path, full_board: bool = False) -> None:
    """Collect the exact component sizes from the configured Classic maze."""
    pygame.display.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)
    try:
        config = load(ROOT/'config.json', lambda _: None)
        registration = json.loads((UI_ART / 'court-hd.json').read_text())
        step_x, step_y, x, y = registration['fit']
        assert (step_x, step_y) == (124, 74)
        source = ExternalMaze()
        origin = (x, y)
        materials = image(UI_ART / 'procedural-wall-review.png')
        requests: set[ComponentKey] = set()
        seeds = (42,) if full_board else (config.seed, 42, 137, 31415)
        if full_board:
            geometry.COMPONENT_SAMPLE = pygame.Rect(
                -124, -74, 13*124, 9*74)
        for seed in dict.fromkeys(seeds):
            maze = Engine(replace(config, seed=seed), source).snapshot().maze
            assert (maze.width, maze.height) == (11, 7)
            edges = {((c, r), (cc, rr)) for (r, c), (rr, cc) in maze.edges
                     if edge_side(((r, c), (rr, cc)), maze) is None}
            field = pygame.Rect(*origin, step_x*maze.width, step_y*maze.height)
            runs = Plan(edges, origin, field, materials)
            runs.keys = set()
            runs.layout()
            requests.update(runs.keys)
        library = {(0, width, 21, variant) for variant, width in
                   enumerate((24, 27, 36, 40, 43, 53, 59, 64))}
        details = {(3, 72, 44, 0), (4, 72, 44, 0),
                   (5, 25, 36, 0), (6, 24, 29, 0)}
        keys = sorted(requests | library | details)
        folder.mkdir(parents=True, exist_ok=True)
        request = folder / REQUESTS
        request.write_text(json.dumps(keys) + chr(10), encoding='utf-8')
        print(f'{len(requests)} sample components, {len(keys)} total renders')
    finally:
        pygame.display.quit()


RGB = tuple[int, int, int]
NEUTRAL: RGB = (0x8C, 0x77, 0x78)
ILLUMINATED: RGB = (0xCB, 0xA6, 0x7C)
SHADOWED: RGB = (0x73, 0x64, 0x70)
MOSS: RGB = (0x5D, 0x5C, 0x12)


def stone_tone(luma: float) -> RGB:
    """Map Blender's rendered sRGB luminance through the art references."""
    points: tuple[tuple[int, RGB], ...] = (
        (0, (0, 0, 0)), (52, (48, 42, 47)), (78, (76, 65, 74)),
        (105, SHADOWED), (128, NEUTRAL), (150, ILLUMINATED),
        (255, (255, 245, 223)),
    )
    for (lo, a), (hi, b) in zip(points, points[1:]):
        if luma <= hi:
            w = (luma-lo)/(hi-lo)
            red, green, blue = (round(x+(y-x)*w) for x, y in zip(a, b))
            return red, green, blue
    return points[-1][1]


def grade(part: Image.Image, kind: int) -> Image.Image:
    """Grade final rendered RGB while retaining material detail and alpha."""
    pixels = bytearray(part.tobytes())
    for i in range(0, len(pixels), 4):
        r, g, b, alpha = pixels[i:i+4]
        if not alpha or (g-r > 13 and b-r > 12):
            continue
        luma = .2126*r + .7152*g + .0722*b
        stone = stone_tone(luma)
        moss = (1. if kind in (5, 6) else
                min(1., max(0., (g-r+3)/10), max(0., (.73-b/max(g, 1))*8)))
        delta = luma-81
        foliage = MOSS[0]+delta*.83, MOSS[1]+delta*.85, MOSS[2]+delta*.37
        # Retain local mineral color differences around the graded ramp.
        source = (r-g-luma*.075, g-r+luma*.075, b-g+luma*.19)
        for channel in range(3):
            rock = stone[channel]+source[channel]*.19
            value = rock*(1-moss)+foliage[channel]*moss
            pixels[i+channel] = max(0, min(255, round(value)))
    return Image.frombytes('RGBA', part.size, bytes(pixels))


def pack(folder: Path, full_board: bool = False) -> None:
    """Pack the transparent PNGs without scaling or changing registration."""
    keys = json.loads((folder/REQUESTS).read_text(encoding='utf-8'))
    cols = 10
    page = Image.new('RGBA', (cols*FRAME, ((len(keys)+cols-1)//cols)*FRAME))
    regions = {}
    for i, key in enumerate(keys):
        name = '-'.join(map(str, key))
        with Image.open(folder/f'{name}.png') as part:
            assert part.mode == 'RGBA' and part.size == (FRAME, FRAME), key
            bounds = part.getchannel('A').getbbox()
            assert bounds is not None, key
            l, t, r, b = bounds
            assert 0 < l < r < FRAME and 0 < t < b < FRAME, key
            x, y = i % cols * FRAME, i // cols * FRAME
            page.paste(grade(part.crop(bounds), int(key[0])), (x, y))
            regions[name] = [x, y, r-l, b-t, l-FRAME//2, t-FRAME//2]
    target = folder/'full-board-components' if full_board else ATLAS
    page.save(target.with_suffix('.png'))
    data = json.dumps(regions, indent=2) + chr(10)
    target.with_suffix('.json').write_text(data, encoding='utf-8')


def main() -> None:
    """Run the requested step of the local component pipeline."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'pack'))
    parser.add_argument('folder', type=Path)
    parser.add_argument('--full-board', action='store_true')
    args = parser.parse_args()
    (plan if args.action == 'plan' else pack)(args.folder, args.full_board)


if __name__ == '__main__':
    main()
