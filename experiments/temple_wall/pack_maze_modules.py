"""Pack the native Blender wall modules as trimmed Pygame atlas regions."""
import argparse
import json
from pathlib import Path

from PIL import Image

ANCHOR_X, ANCHOR_Y = 80, 123
PAGE = 7
TILE_W, TILE_H = 160, 186


def main() -> None:
    """Verify coverage and retain the world-space anchor of each frame."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('renders', type=Path)
    parser.add_argument('atlas', type=Path)
    args = parser.parse_args()
    names = [f'{mask}-plain' for mask in range(1, 16)]
    names.extend(f'{mask}-{style}' for mask in (3, 6, 9, 12)
                 for style in ('carved', 'cyan'))
    rows = (len(names) + PAGE - 1) // PAGE
    atlas = Image.new('RGBA', (PAGE*TILE_W, rows*TILE_H))
    regions = {}
    for index, key in enumerate(names):
        with Image.open(args.renders / f'{key}.png') as rgba:
            assert rgba.size == (TILE_W, TILE_H) and rgba.mode == 'RGBA'
            bounds = rgba.getchannel('A').getbbox()
            assert bounds is not None
            l, t, r, b = bounds
            assert 0 < l < r < TILE_W and 0 < t < b < TILE_H, key
            x, y = index % PAGE * TILE_W, index // PAGE * TILE_H
            atlas.paste(rgba.crop(bounds), (x, y))
            regions[key] = [x, y, r-l, b-t, ANCHOR_X-l, ANCHOR_Y-t]
    atlas.save(args.atlas.with_suffix('.png'))
    args.atlas.with_suffix('.json').write_text(
        json.dumps(regions, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
