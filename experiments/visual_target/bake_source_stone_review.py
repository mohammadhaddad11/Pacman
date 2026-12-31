"""Bake the Classic Level 1 review atlas from the unretouched source crops."""
import json
from pathlib import Path

from PIL import Image

from white_sheet_review import Stone

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT/"assets/game"


def bake(scale: float, name: str) -> None:
    """Uniformly scale source segments and package their registered crops."""
    stone = Stone()

    def source(key: str, box: tuple[int, int, int, int]) -> Image.Image:
        x, y = stone.offsets[key]
        l, t, r, b = box
        crop = stone.art[key].crop((l-x, t-y, r-x, b-y))
        return crop.resize((round(crop.width*scale), round(crop.height*scale)),
                           Image.Resampling.LANCZOS)

    parts = {
        "east": source("EW", (155, 94, 592, 264)),
        "east-alt": source("EW-alternate", (156, 25, 523, 195)),
        "left-tip": source("EW", (46, 94, 160, 264)),
        "right-tip": source("EW", (515, 94, 629, 264)),
        "south": source("NS", (741, 216, 851, 575)),
        "north-tip": source("NS", (741, 216, 851, 293)),
        "plain-elbow": source("EW", (246, 94, 356, 264)),
        "NE": source("NE", (55, 587, 165, 755)),
        "NW": source("NW", (1074, 594, 1184, 772)),
        "SE": source("SE", (67, 291, 177, 461)),
        "SW": source("SW", (522, 293, 632, 463)),
    }
    if scale != .5:
        # Register the wrap at common horizontal and vertical mortar breaks.
        parts["east"] = source("EW", (156, 94, 521, 264))
        parts["south"] = source("NS", (741, 215, 851, 573))
    tip_top = source("NS", (741, 294, 851, 371))
    tip_face = source("NS-exposed-face", (740, 694, 850, 754))
    tip = Image.new("RGBA", (tip_top.width, tip_top.height+tip_face.height))
    tip.alpha_composite(tip_top)
    tip.alpha_composite(tip_face, (0, tip_top.height))
    parts["south-tip"] = tip
    old = json.loads((ART/"wall-runs124.json").read_text("utf-8"))
    tee = next(region for name, region in old.items()
               if name.startswith("tee:711,540,828,653:"))
    x, y, w, h = tee
    current = Image.open(ART/"wall-runs124.png")
    parts["existing-tee"] = current.crop((x, y, x+w, y+h))
    atlas = Image.new("RGBA", (512, 1600))
    table = {}
    x = y = line = 0
    for key, part in parts.items():
        if x+part.width > atlas.width:
            x, y, line = 0, y+line, 0
        atlas.paste(part, (x, y))
        table[key] = [x, y, part.width, part.height]
        x += part.width
        line = max(line, part.height)
    atlas.crop((0, 0, 512, y+line)).save(ART/f"{name}.png")
    (ART/f"{name}.json").write_text(json.dumps(table, indent=2))


if __name__ == "__main__":
    bake(.5, "source-stone-review")
    bake(.60, "source-stone-060")
    bake(.65, "source-stone-065")
