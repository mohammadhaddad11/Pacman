"""Slice the supplied Moss Court modules into projection-sized atlas pages."""
import json
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "assets" / "game"
KIT = ROOT/"experiments/source_assets/lvl1"/"Moss_Court_Final_Environment_Kit"
KIT = KIT/"sprites"
# Rows have different gutters, especially around the orb statue.
ROWS = (
    (600, (505, 1030), (505, 1030),
     ("north", "open", "ivywall", "south", "transition", "ledge")),
    (510, (500, 1000), (500, 1000),
     ("mourner", "fallA", "", "side", "", "fallB")),
    (535, (765,), (765,), ("NW", "NE", "SW", "SE")),
    (449, (640, 1050), (410, 970),
     ("gate", "banner", "torch", "orb", "", "stairs")),
    (510, (520, 1040), (500, 990),
     ("windowA", "windowB", "coping", "rail", "basin", "rock")),
)


def sources() -> dict[str, Image.Image]:
    """Trim transparent gutters without flattening the original alpha."""
    result = {}
    for i, (split, upper, lower, names) in enumerate(ROWS, 1):
        sheet = Image.open(next(KIT.glob(f"{i:02}_*.png"))).convert("RGBA")
        labels = iter(names)
        for y, bottom, cuts in ((0, split, upper), (split, 1024, lower)):
            for left, right in zip((0, *cuts), (*cuts, 1536)):
                name = next(labels)
                if name:
                    piece = sheet.crop((left, y, right, bottom))
                    box = piece.getchannel("A").point(
                        lambda a: 255 if a > 12 else 0).getbbox()
                    result[name] = piece.crop(box)
    return result


def make() -> None:
    """Bake native pixel stamps and their ground registration points."""
    pieces = sources()
    facade = pieces["north"]
    pieces["column"] = facade.crop((0, 0, facade.width//5, facade.height))
    torch = pieces["torch"]
    flame_box = (0, 0, torch.width, torch.height//2)
    for i, gain in enumerate((.87, .94, 1.02, 1.09)):
        variant = torch.copy()
        flame = ImageEnhance.Brightness(torch.crop(flame_box)).enhance(gain)
        variant.paste(flame, flame_box)
        pieces[f"torch{i}"] = variant
    pages = {}
    for label in json.loads((ART/"moss.json").read_text()):
        size = int(label)
        row = round(size*86/144)
        stamps = {}

        def add(name: str, source: str, width: float, height: float,
                anchor: tuple[float, float], fit: bool = False,
                mirror: bool = False) -> None:
            dims = round(size*width), round(size*height)
            part = pieces[source]
            if mirror:
                part = ImageOps.mirror(part)
            if fit:
                part = ImageOps.contain(part, dims, Image.Resampling.LANCZOS)
            else:
                part = part.resize(dims, Image.Resampling.LANCZOS)
            ax, ay = anchor
            stamps[name] = part, round(part.width*ax), round(part.height*ay)

        for i, source in enumerate(("north", "ivywall")):
            add(f"north{i}", source, 1.015, .75, (0, .98))
        for key, source in (("south0", "south"), ("south1", "transition"),
                            ("southA", "windowA"), ("southB", "windowB"),
                            ("southLip", "coping")):
            add(key, source, 1.015, .48 if key != "southLip" else .17,
                (0, .05))
        for side in ("west", "east"):
            west = side == "west"
            add(side, "side", .43, (row+1)/size, (int(west), 0), mirror=west)
            add(side+"Rail", "rail", .22, (row+1)/size, (int(west), 0))
        for name in ("NW", "NE", "SW", "SE"):
            add(name, name, .82, .68, (int(name.endswith("W")),
                                       int(name.startswith("N"))), True)
        for i, scale in enumerate((1.48, 1.31, 1.16, 1.02)):
            add(f"gate{i}", "gate", scale, 1.27, (.5, 1), True)
        add("gateOpen", "open", 1.48, 1.27, (.5, 1), True)
        for key, source, width, height in (
                ("banner", "banner", .48, .69), ("torch", "torch", .28, .48),
                ("smallFall", "fallA", .77, .92),
                ("mourner", "mourner", .95, 1.45),
                ("orb", "orb", .95, 1.45),
                ("largeWest", "fallA", .94, 1.46),
                ("largeEast", "fallB", .94, 1.46),
                ("pool", "basin", .95, .46),
                ("stairs", "stairs", 1.1, .57)):
            add(key, source, width, height, (.5, 1), True)
        add("column", "column", .20, .76, (.5, .98))
        for i in range(4):
            add(f"torch{i}", f"torch{i}", .28, .48, (.5, 1), True)
        atlas = Image.new("RGBA", (size*7, size*8))
        rects = {}
        x = y = line = 0
        for key, (part, ax, ay) in stamps.items():
            w, h = part.size
            if x+w > atlas.width:
                x, y, line = 0, y+line, 0
            assert y+h <= atlas.height
            atlas.paste(part, (x, y))
            rects[key] = [x, y, w, h, ax, ay]
            x += w
            line = max(line, h)
        atlas.crop((0, 0, atlas.width, y+line)).save(
            ART/f"moss-boundary{size}.png")
        pages[label] = rects
    (ART/"moss-boundary.json").write_text(json.dumps({"pages": pages}))
    # Keep only the original woodland clearing behind the modular buildings.
    backdrop = ROOT/"experiments/source_assets/lvl1/woodland_background.png"
    forest = Image.open(backdrop)
    forest.crop((265, 0, 1400, 940)).save(ART/"moss-boundary-background.png")


if __name__ == "__main__":
    make()
