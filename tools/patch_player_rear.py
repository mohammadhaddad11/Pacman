"""Replace only the two corrected rear frames in the Moss Court atlases."""
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"experiments"/"visual_target"))

from bake import RES  # noqa: E402
from prepare_scenery import clean  # noqa: E402

ART = ROOT/"assets"/"game"
ASSETS = ROOT/"experiments/source_assets"
OUT = ROOT/"artifacts"/"equipment-review"
KEYS = ("player230", "player231")
Rect = list[int]


def rect_box(rect: Rect) -> tuple[int, int, int, int]:
    """Read just the texture rectangle from one existing atlas entry."""
    x, y, w, h, _, _ = rect
    return x, y, x+w, y+h


def rgba(path: Path) -> Image.Image:
    """Load an independent copy of a source or atlas."""
    with Image.open(path) as source:
        return source.convert("RGBA")


def same(a: Image.Image, b: Image.Image) -> bool:
    """Compare all four channels, including pixels under transparency."""
    return a.size == b.size and a.tobytes() == b.tobytes()


def frame(sheet: Image.Image, row: int) -> Image.Image:
    """Retain the existing fourth-column crop and base sole anchor."""
    sprite = clean(sheet.crop((1330, row*887//2, 1774, (row+1)*887//2)))
    bounds = sprite.getchannel("A").getbbox()
    if bounds is None:
        raise ValueError("The corrected cell has no visible sprite.")
    cropped = sprite.crop(bounds)
    dims = round(cropped.width*.24), round(cropped.height*.24)
    im = cropped.resize(dims, RES)
    canvas = Image.new("RGBA", (144, 108))
    anchor = (218, 225)[row]
    canvas.paste(im, (72-round((anchor-bounds[0])*.24), 108-im.height))
    return canvas.resize((173, 130), RES)


def alpha_bounds(sprite: Image.Image) -> tuple[int, int, int, int]:
    """Read the legacy scaled-atlas trim boundary."""
    bounds = sprite.getchannel("A").point(lambda p: 255 if p >= 8 else 0)
    rect = bounds.getbbox()
    if rect is None:
        raise ValueError("The rear sprite trim is empty.")
    return rect


def main() -> None:
    """Validate source cells and stage exact in-place atlas replacements."""
    original = rgba(ASSETS/"player2.png")
    donor = rgba(ASSETS/"player1.png")
    if original.size != (1774, 887) or donor.size != original.size:
        raise ValueError("Expected two 1774 × 887 player sheets.")
    merged = original.copy()
    merged.paste(donor.crop((1330, 0, 1774, 887)), (1330, 0))
    if not same(merged.crop((0, 0, 1330, 887)),
                original.crop((0, 0, 1330, 887))):
        raise ValueError("The six untouched cells changed.")

    base: dict[str, dict[str, Rect]] = json.loads(
        (ART/"moss.json").read_text(encoding="utf-8")
    )
    scaled: dict[str, dict[str, Rect]] = json.loads(
        (ART/"moss-actors.json").read_text(encoding="utf-8")
    )
    largest = str(max(map(int, base)))
    legacy = [frame(original, r) for r in range(2)]
    corrected = [frame(merged, r) for r in range(2)]
    staged = []
    for label, atlas_map in (("moss", base), ("moss-actors", scaled)):
        for size, table in atlas_map.items():
            path = ART/f"{label}{size}.png"
            old = rgba(path)
            updated = old.copy()
            for index, key in enumerate(KEYS):
                rect = rect_box(table[key])
                dims = tuple(table[key][2:4])
                if label == "moss-actors":
                    big_dims = tuple(base[largest][key][2:4])
                    before = legacy[index].resize(big_dims, RES)
                    # Use the original normal crop and dimensions even
                    # where the replacement has a wider alpha fringe.
                    trim = alpha_bounds(before)
                    after = corrected[index].resize(big_dims, RES).crop(trim)
                    before = before.crop(trim)
                else:
                    before, after = legacy[index], corrected[index]
                expected = before.resize(dims, RES)
                replacement = after.resize(dims, RES)
                current = old.crop(rect)
                if not (same(expected, current) or same(replacement, current)):
                    detail = f"Unexpected original in {path.name}:{key}"
                    raise ValueError(detail)
                updated.paste(replacement, rect[:2])
            # Restore both rectangles in a verification copy so the equality
            # check covers every other atlas pixel, including Super Gum.
            verify = updated.copy()
            for key in KEYS:
                rect = rect_box(table[key])
                verify.paste(old.crop(rect), rect[:2])
            if ImageChops.difference(verify, old).getbbox(alpha_only=False):
                raise ValueError(f"Unexpected changes outside {KEYS}: {path}")
            staged.append((path, updated))

    OUT.mkdir(parents=True, exist_ok=True)
    merged.save(OUT/"player2-column4-merged.png")
    for path, updated in staged:
        pending = path.with_suffix(".tmp")
        updated.save(pending, format="PNG")
        pending.replace(path)
    print(f"Patched {len(staged)} atlases; all other RGBA pixels unchanged.")


if __name__ == "__main__":
    main()
