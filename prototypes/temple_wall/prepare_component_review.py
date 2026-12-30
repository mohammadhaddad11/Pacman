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
                   enumerate((44, 48, 58, 63, 67, 69, 72, 78))}
        details = {(3, 72, 44, 0), (4, 72, 44, 0),
                   (5, 25, 36, 0), (6, 24, 29, 0)}
        keys = sorted(requests | library | details)
        folder.mkdir(parents=True, exist_ok=True)
        request = folder / REQUESTS
        request.write_text(json.dumps(keys) + chr(10), encoding='utf-8')
        print(f'{len(requests)} sample components, {len(keys)} total renders')
    finally:
        pygame.display.quit()


def neutralize_stone(part: Image.Image, kind: int) -> Image.Image:
    """Reduce yellow mineral cast while retaining rendered color and relief."""
    if kind in (5, 6):
        return part
    pixels = bytearray(part.tobytes())
    for i in range(0, len(pixels), 4):
        r, g, b, alpha = pixels[i:i+4]
        if not alpha or g-r > 3 or g-b < 7 or b >= r:
            continue
        luma = .2126*r + .7152*g + .0722*b
        # Limit the correction to yellow-brown stone. Let bright worn edges
        # retain more of the original warm light and leave the joints dark.
        strength = .44 - .16*min(1., max(0., (luma-120)/59))
        for channel, value in enumerate((r, g, b)):
            pixels[i+channel] = round(value+(luma-value)*strength)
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
            cropped = neutralize_stone(part.crop(bounds), int(key[0]))
            page.paste(cropped, (x, y))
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
