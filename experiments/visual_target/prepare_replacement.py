"""Normalize the two supplied test sheets into socket-registered review art."""
import json
from collections import defaultdict

from PIL import Image

from layout import CH, CW, H, HERE, KIT, V, project

OUT = HERE / "replacement"
SOURCE = HERE.parents[1] / "experiments/source_assets"
RES = Image.Resampling.LANCZOS
Point = tuple[float, float]
Layer = tuple[float, str, int, int]
Edge = tuple[int, int, int]


def clean(im: Image.Image) -> Image.Image:
    """Remove faint matte residue and normalize the opaque interior."""
    im = im.convert("RGBA")
    im.putalpha(im.getchannel("A").point(
        lambda a: min(255, max(0, round((a-20)*255/225)))))
    return im


def band(src: Image.Image, upper: Edge, lower: Edge,
         w: int, h: int) -> Image.Image:
    """Register one surface between measured horizontal edges."""
    l, r, y = upper
    a, b, z = lower
    return src.transform((w, h), Image.Transform.QUAD,
                         (l, y, a, z, b, z, r, y),
                         Image.Resampling.BICUBIC)


def strip(src: Image.Image, edges: tuple[Edge, Edge, Edge],
          width: int, cap: int) -> Image.Image:
    """Normalize the top plane and the 84-pixel rise independently at 2x."""
    im = Image.new("RGBA", (width, cap+84))
    im.paste(band(src, edges[0], edges[1], width, cap), (0, 0))
    im.paste(band(src, edges[1], edges[2], width, 84), (0, cap))
    return im


def save(name: str, im: Image.Image) -> None:
    """Write the display-sized tile from the double-resolution master."""
    im.resize((im.width//2, im.height//2), RES).save(OUT / (name+".png"))


def elbows(src: Image.Image) -> None:
    """Register each authored turn to flush half-cell socket planes."""
    # name, axial stem edges, horizontal arm edges (back, lip, sole).
    cuts = (
        ("NE", ((1043, 1122, 35), (1030, 1137, 251),
                (1033, 1153, 469)),
         ((1146, 1462, 207), (1153, 1467, 251), (1153, 1461, 469))),
        ("NW", ((348, 448, 544), (333, 453, 766), (332, 450, 982)),
         ((69, 334, 720), (52, 333, 766), (51, 332, 982))),
        ("SE", ((588, 710, 582), (572, 684, 778), (575, 683, 996)),
         ((708, 953, 581), (690, 963, 625), (685, 955, 803))),
        ("SW", ((1322, 1433, 583), (1334, 1448, 778), (1332, 1445, 996)),
         ((1077, 1325, 586), (1050, 1331, 625), (1057, 1330, 802))),
    )
    for name, stem, arm in cuts:
        im = Image.new("RGBA", (220, 216))
        north, east = "N" in name, "E" in name
        # 44 display pixels of stem plus 50 of horizontal extension.
        im.paste(strip(src, stem, 88, 112), (16 if east else 116, 10))
        im.paste(strip(src, arm, 100, 52),
                 (104 if east else 16, 70 if north else 10))
        im.save(OUT / ("master_"+name+".png"))
        save(name, im)


def poses(src: Image.Image) -> None:
    """Register eight poses by planted sole, with one common body scale."""
    # Local x at midpoint of planted feet, or center of the weight-bearing
    # foot for stride poses. All y anchors are the visible sole baseline.
    feet = ((259, 221, 217, 192), (195, 121, 307, 206))
    for row in range(2):
        for col in range(4):
            x, y = col*src.width//4, row*src.height//2
            tile = src.crop((x, y, (col+1)*src.width//4,
                             (row+1)*src.height//2))
            box = tile.getchannel("A").getbbox()
            assert box
            tile = tile.crop(box)
            scale = .225
            tile = tile.resize((round(tile.width*scale),
                                round(tile.height*scale)), RES)
            left = 64-round((feet[row][col]-box[0])*scale)
            assert left >= 0 and left+tile.width <= 128 and tile.height <= 92
            im = Image.new("RGBA", (128, 92))
            im.paste(tile, (left, 92-tile.height))
            alpha = im.getchannel("A")
            assert alpha.getextrema() == (0, 255)
            sole = alpha.crop((52, 84, 77, 92))
            if row:
                assert sole.point(lambda a: 255 if a >= 128 else 0).getbbox()
            else:
                # The idle pivot lies between two weight-bearing feet.
                assert alpha.crop((0, 84, 64, 92)).getbbox()
                assert alpha.crop((64, 84, 128, 92)).getbbox()
            im.save(OUT / f"brute{col}{row}.png")


def build() -> None:
    """Prepare both art families and splice elbows into the existing layout."""
    OUT.mkdir(exist_ok=True)
    src = clean(Image.open(SOURCE / "walls.png"))
    straight = strip(src, ((78, 518, 163), (63, 529, 210),
                           (64, 530, 431)), 288, 52)
    axial = strip(src, ((734, 804, 29), (690, 850, 248),
                        (691, 846, 481)), 88, 172)
    master = Image.new("RGBA", (104, 270))
    master.paste(axial, (8, 6))
    master.save(OUT / "master_NS.png")
    elbows(src)
    poses(clean(Image.open(SOURCE / "Bokoblin2.png")))
    connections: dict[Point, set[str]] = defaultdict(set)
    x: float
    y: float
    for x, y in H:
        connections[x, y].add("E")
        connections[x+1, y].add("W")
    for x, y in V:
        connections[x, y].add("S")
        connections[x, round(y+1, 4)].add("N")
    corners = {p: "".join(sorted(d, key="NSEW".index))
               for p, d in connections.items()
               if d & {"N", "S"} and d & {"E", "W"}}
    old = json.loads((KIT / "layers.json").read_text("utf-8"))
    pillars = {project(x, y+.13) for x, y in corners}
    layers: list[Layer] = [entry for entry in old
                           if entry[1] not in ("wall", "vertical") and
                           not (entry[1] == "ivy" and
                                tuple(entry[2:]) in pillars)]
    for (x, y), name in corners.items():
        px, py = project(x, y)
        # Padded master convention: inset (8,5), nominal left and top
        # (-22,-85) NE, (-72,-55) SW relative to the floor intersection.
        left = px - (22 if "E" in name else 72) - 8
        top = py - (85 if "N" in name else 55) - 5
        layers.append((y, name, left+55, top+108))
    for x, y in H:
        px, py = project(x, y)
        a = 72 if (x, y) in corners else 0
        b = 72 if (x+1, y) in corners else CW
        if b > a:
            name = f"east_{a}_{b}"
            save(name, straight.crop((2*a, 0, 2*b, 136)))
            layers.append((y, name, px+(a+b)//2, py+13))
    for x, y in V:
        px, py = project(x, y)
        a = 43 if (x, y) in corners else 0
        b = 43 if (x, round(y+1, 4)) in corners else CH
        if b > a:
            name = f"south_{a}_{b}"
            im = Image.new("RGBA", (88, 2*(b-a)+84))
            im.paste(axial.crop((0, 2*a, 88, 2*b)), (0, 0))
            im.paste(axial.crop((0, 172, 88, 256)), (0, 2*(b-a)))
            save(name, im)
            layers.append((y+b/CH-.001, name, px, py+b))
    ordered = sorted(layers, key=tuple)
    (OUT / "layers.json").write_text(json.dumps(ordered), "utf-8")
    assert len(corners) == 8 and len(set(corners.values())) == 4


if __name__ == "__main__":
    build()
