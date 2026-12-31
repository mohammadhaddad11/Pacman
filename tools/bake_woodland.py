"""Prepare small modular woodland sprites from the supplied art."""
import json
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "game"
RES = Image.Resampling.LANCZOS


def cut(name: str, box: tuple[int, int, int, int],
        width: int = 960) -> Image.Image:
    """Crop a module at the source sheet's reference coordinates."""
    with Image.open(ROOT/"experiments/source_assets"/f"{name}.png") as source:
        ratio = source.width/width
        l, t, r, b = (round(v*ratio) for v in box)
        return source.convert("RGBA").crop((l, t, r, b))


def plant(col: int, row: int) -> Image.Image:
    """Extract one plant or vine from the approved foliage sheet."""
    w, h = 1774, 887
    return cut("addons", (col*w//4, row*h//2, (col+1)*w//4, (row+1)*h//2), w)


def trim(sprite: Image.Image) -> Image.Image:
    """Remove transparent margins before determining placement offsets."""
    bounds = sprite.getchannel("A").point(
        lambda p: 255 if p > 35 else 0
    ).getbbox()
    return sprite.crop(bounds) if bounds else sprite


def stream() -> Image.Image:
    """Extract blue flow pixels only from the supplied reference waterfall."""
    sprite = cut("pac1", (1, 203, 59, 352), 860)
    channel = Image.new("L", sprite.size)
    masks = []
    for index, rgb in enumerate(sprite.convert("RGB").getdata()):
        r, g, b = rgb
        x, y = index % sprite.width, index//sprite.width
        edge = min(1, x/8, (sprite.width-x-1)/8, y/10,
                   (sprite.height-y-1)/12)
        masks.append(int(edge*min(235, max(0, (b-max(r, g)-10)*8))))
    channel.putdata(masks)
    sprite.putalpha(channel.filter(ImageFilter.GaussianBlur(.6)))
    return sprite


def main() -> None:
    """Bake predictable sizes and opacity steps for ordinary bitmap blits."""
    sources = {
        "fern": plant(0, 1), "leaf": plant(1, 1), "flowers": plant(2, 1),
        "bracken": plant(3, 1), "vine": plant(1, 0),
        "rock": cut("blocks", (672, 451, 745, 519)),
        "pillar": cut("blocks", (113, 259, 205, 410)),
        "arch": cut("blocks", (299, 133, 402, 259)),
        "waterfall": stream(),
        "pool": cut("blocks", (451, 57, 528, 117)),
    }
    parts = {}
    for key, sprite in sources.items():
        sprite = trim(sprite)
        for size in (24, 32, 40, 52, 64, 80, 100, 124, 148):
            frame = ImageOps.contain(sprite, (size, size), RES)
            for step in range(1, 5):
                im = frame.copy()
                alpha = im.getchannel("A").point(
                    [round(p*step/4) for p in range(256)]
                )
                im.putalpha(alpha)
                parts[f"{key}/{size}/{step}"] = im
    dirt = cut("blocks", (648, 31, 729, 114)).convert("RGB")
    dirt = ImageOps.fit(dirt, (112, 80), RES)
    tint = ImageOps.colorize(ImageOps.grayscale(dirt), "#18211b", "#596244")
    for i in range(4, 13):
        parts[f"earth/{i}"] = ImageEnhance.Brightness(tint).enhance(i/10)
    atlas = Image.new("RGBA", (1152, 6000))
    rects = {}
    x = y = h = 0
    for name, sprite in parts.items():
        if x+sprite.width > atlas.width:
            x, y, h = 0, y+h, 0
        atlas.paste(sprite, (x, y))
        rects[name] = x, y, sprite.width, sprite.height
        x += sprite.width
        h = max(h, sprite.height)
    atlas.crop((0, 0, atlas.width, y+h)).save(OUT/"woodland.png")
    (OUT/"woodland.json").write_text(json.dumps(rects), encoding="utf-8")


if __name__ == "__main__":
    main()
