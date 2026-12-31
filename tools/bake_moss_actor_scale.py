"""Build separate actor sheets without touching scenery or effects."""
import json
from pathlib import Path

from PIL import Image

ART = Path(__file__).resolve().parents[1] / "assets" / "game"
HEIGHT = {"player": 1.8, "slime": 1.1, "brute": 1.8, "guardian": 1.6,
          "beast": 2.2, "boss": 2.8}
CORRIDOR = 100 / 144  # Open distance between two 44/144 wall sockets.


def family(name: str) -> str | None:
    """Select only rendered character frames, leaving effects untouched."""
    if name.startswith(("player", "brute")):
        return "player" if name.startswith("player") else "brute"
    for kind in ("nature", "ice", "lava", "shadow"):
        if name.startswith(kind) and name[len(kind):].isdigit():
            return "slime"
    return None


def main() -> None:
    """Trim alpha and apply one uniform factor per family and scale."""
    base = json.loads((ART/"moss.json").read_text(encoding="utf-8"))
    largest = max(map(int, base))
    frames: dict[str, tuple[Image.Image, int, int, str]] = {}
    maximum: dict[str, int] = {}
    with Image.open(ART/f"moss{largest}.png") as source:
        for key, (x, y, w, h, ax, ay) in base[str(largest)].items():
            kind = family(key)
            if kind is None:
                continue
            sprite = source.crop((x, y, x+w, y+h)).convert("RGBA")
            bounds = sprite.getchannel("A").point(
                lambda value: 255 if value >= 8 else 0
            ).getbbox()
            if bounds is None:
                continue
            l, t, _, _ = bounds
            sprite = sprite.crop(bounds)
            frames[key] = sprite, ax-l, ay-t, kind
            maximum[kind] = max(maximum.get(kind, 0), sprite.height)

    atlas_width = 1024
    result = {}
    for size in sorted(map(int, base)):
        cells = []
        rects = {}
        x = y = row = 0
        for key, (sprite, ax, ay, kind) in frames.items():
            # A single scale for all poses in each family preserves motion.
            scale = size*CORRIDOR*HEIGHT[kind]/maximum[kind]
            w, h = max(1, round(sprite.width*scale)), max(
                1, round(sprite.height*scale)
            )
            if x+w > atlas_width:
                x, y, row = 0, y+row, 0
            raster = sprite.resize((w, h), Image.Resampling.LANCZOS)
            cells.append((raster, (x, y)))
            rects[key] = x, y, w, h, round(ax*scale), round(ay*scale)
            x += w
            row = max(row, h)
        atlas = Image.new("RGBA", (atlas_width, y+row))
        for raster, position in cells:
            atlas.paste(raster, position)
        atlas.save(ART/f"moss-actors{size}.png")
        result[str(size)] = rects
    (ART/"moss-actors.json").write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main()
