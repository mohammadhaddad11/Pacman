"""Art direction and encounter rosters for the dungeon campaign."""
from dataclasses import dataclass

RGB = tuple[int, int, int]


@dataclass(frozen=True)
class Theme:
    """Define a stage's textures, gem accent, enemies and signature trap."""

    name: str
    subtitle: str
    color: RGB
    stone: RGB
    tiles: tuple[int, int, int]
    wall: int
    ornament: int
    gem: int
    roster: tuple[str, str, str, str]
    trap: str


THEMES = (
    Theme("Forest Sanctuary", "ROOTS IN THE STONE", (166, 226, 142),
          (185, 205, 159), (0, 3, 6), 0, 0, 0,
          ("slime", "brute", "slime", "beast"), "spikes"),
    Theme("Ancient Ruins", "THE WEATHERED GATE", (230, 174, 117),
          (210, 186, 161), (2, 8, 11), 1, 1, 3,
          ("brute", "slime", "guardian", "slime"), "spikes"),
    Theme("Royal Castle", "HALL OF THE OLD CROWN", (233, 205, 153),
          (226, 215, 200), (2, 5, 8), 2, 2, 3,
          ("beast", "brute", "guardian", "beast"), "dart"),
    Theme("Poison Caverns", "THE VIOLET DEEP", (218, 149, 248),
          (155, 129, 196), (3, 6, 10), 0, 3, 4,
          ("slime", "guardian", "slime", "brute"), "rune"),
    Theme("Frozen Temple", "BENEATH THE BLUE ICE", (143, 222, 252),
          (159, 210, 250), (4, 2, 5), 2, 0, 1,
          ("beast", "slime", "guardian", "beast"), "spikes"),
    Theme("Desert Tomb", "SAND AND SEALED RELICS", (252, 198, 120),
          (231, 192, 141), (5, 6, 2), 2, 1, 3,
          ("brute", "guardian", "beast", "brute"), "dart"),
    Theme("Volcanic Forge", "THE CRUCIBLE", (255, 146, 100),
          (204, 141, 124), (9, 11, 13), 3, 3, 2,
          ("slime", "brute", "guardian", "warlord"), "fire"),
    Theme("Forgotten Observatory", "THE ASTRAL MECHANISM", (132, 223, 214),
          (155, 192, 193), (8, 10, 12), 1, 2, 1,
          ("guardian", "beast", "guardian", "brute"), "dart"),
    Theme("Shadow Crypt", "THE LAST VIGIL", (196, 155, 245),
          (142, 129, 167), (8, 10, 11), 1, 0, 4,
          ("beast", "warlord", "slime", "guardian"), "rune"),
    Theme("Demon Fortress", "THE CRIMSON THRONE", (253, 133, 135),
          (168, 120, 136), (9, 12, 13), 3, 3, 2,
          ("warlord", "beast", "guardian", "brute"), "fire"),
)


def for_level(index: int) -> Theme:
    """Return the stage theme from a one-based campaign level."""
    return THEMES[(index - 1) % len(THEMES)]
