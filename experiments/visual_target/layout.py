"""Shared immutable geometry for the standalone Moss Court study."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE / "baked"
SIZE = (1120, 832)
CW, CH = 144, 86
OX, OY = 56, 167
# East-going and south-going unit wall segments, by start coordinate.
H = ([(i, y) for i in range(7) for y in (0, 7)]
     + [(1, 2), (2, 3.5), (3, 3.5), (5, 2), (1, 5.4), (5, 5.4)])
V = ([(x, i) for i in range(7) for x in (0, 7)]
     + [(1, 2), (6, 2), (1, 4.4), (6, 4.4)])
TORCHES = ((0.6, .13), (6.4, .13), (1, 3), (6, 3),
           (.3, 6.9), (6.7, 6.9))
GEMS = ((1.6, 1.15), (2.6, 1.15), (4.4, 1.15), (5.4, 1.15),
        (2.45, 4.45), (3.45, 4.45), (4.45, 4.45), (3.45, 6))


def project(x: float, y: float) -> tuple[int, int]:
    """Project a floor point with zero camera yaw."""
    return round(OX + x * CW), round(OY + y * CH)


def clear(x: float, y: float) -> bool:
    """Check a player's sole against the expanded architectural footprints."""
    if not (.28 < x < 6.72 and .34 < y < 6.66):
        return False
    return not (any(a - .12 < x < a + 1.12 and abs(y - b) < .26
                    for a, b in H)
                or any(abs(x - a) < .24 and b - .22 < y < b + 1.22
                       for a, b in V))
