"""Extract standalone stone surfaces and details for the 2.5D review."""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'experiments/temple_wall/straight_refined_rgba.png'
OUTPUT = ROOT / 'assets/game/procedural-wall-review.png'
PATCH = (96, 64)
CAP = [(100, 22, 130, 35), (141, 22, 165, 36), (174, 22, 197, 37),
       (213, 24, 249, 35), (263, 22, 284, 36), (289, 23, 312, 36)]
LIP = [(25, 63, 63, 76), (102, 63, 126, 75), (153, 64, 177, 75),
       (190, 64, 222, 75), (235, 64, 261, 74), (335, 64, 369, 76)]
FACE = [(73, 99, 111, 114), (120, 100, 161, 115), (202, 98, 237, 115),
        (246, 79, 276, 93), (331, 82, 361, 94), (353, 100, 385, 114)]


def crop(source: Image.Image, box: tuple[int, int, int, int]) -> Image.Image:
    """Read the material at the native render coordinates."""
    l, t, r, b = box
    return source.crop((l*5, t*5, r*5, b*5))


def patch(source: Image.Image, box: tuple[int, int, int, int]) -> Image.Image:
    """Build a continuous patch by reflecting a surface sample."""
    sample = crop(source, box)
    w, h = sample.size
    mosaic = Image.new('RGBA', (w * 6, h * 8))
    for y in range(8):
        for x in range(6):
            tile = sample
            if x % 2:
                tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if y % 2:
                tile = tile.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            mosaic.paste(tile, (x*w, y*h))
    # Keep the detail scale equal on both axes.
    size = (round(mosaic.width / 4.5), round(mosaic.height / 4.5))
    mosaic = mosaic.resize(size, Image.Resampling.LANCZOS)
    x, y = (size[0] - PATCH[0]) // 2, (size[1] - PATCH[1]) // 2
    return mosaic.crop((x, y, x+PATCH[0], y+PATCH[1]))


def detail(source: Image.Image, box: tuple[int, int, int, int],
           size: tuple[int, int], leaves: bool) -> Image.Image:
    """Feather a carving crop or recover plant pixels by their green hue."""
    stamp = crop(source, box).resize(size, Image.Resampling.LANCZOS)
    for y in range(size[1]):
        for x in range(size[0]):
            pixel = stamp.getpixel((x, y))
            assert isinstance(pixel, tuple)
            r, g, b, a = pixel
            edge = min(x, y, size[0]-1-x, size[1]-1-y)
            if leaves:
                a = min(a, max(0, (g-r+1)*25), max(0, (g-b-9)*11))
            else:
                a = min(a, edge * 130)
            stamp.putpixel((x, y), (r, g, b, a))
    return stamp


def main() -> None:
    """Pack material patches separately from vegetation and engravings."""
    source = Image.open(SOURCE).convert('RGBA')
    atlas = Image.new('RGBA', (PATCH[0] * 6, PATCH[1] * 4))
    for row, samples in enumerate((CAP, LIP, FACE)):
        for col, box in enumerate(samples):
            atlas.paste(patch(source, box), (col*PATCH[0], row*PATCH[1]))
    for x, box, size, leaves in [
            (0, (35, 22, 80, 54), (41, 29), False),
            (48, (328, 22, 375, 54), (41, 29), False),
            (96, (122, 46, 150, 86), (25, 36), True),
            (144, (299, 42, 330, 79), (24, 29), True)]:
        atlas.paste(detail(source, box, size, leaves), (x, 192))
    atlas.save(OUTPUT)


if __name__ == '__main__':
    main()
