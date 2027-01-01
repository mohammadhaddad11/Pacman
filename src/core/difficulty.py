"""Tune progression separately from enemy identities."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Difficulty:
    """Additive range and angle, seconds, speed factor and forecast cells."""

    reach: float
    angle: int
    reaction: float
    memory: float
    pace: float
    horizon: int


# Only levels with a roster opt in. Others keep the original shared AI.
DIFFICULTY = {
    1: Difficulty(0, 0, .15, 1.50, 1.00, 1),
    2: Difficulty(.35, 8, .12, 1.75, 1.04, 2),
    3: Difficulty(.55, 12, .11, 1.90, 1.06, 2),
    4: Difficulty(.75, 16, .10, 2.05, 1.08, 2),
    5: Difficulty(.95, 20, .09, 2.20, 1.10, 3),
    6: Difficulty(1.15, 24, .08, 2.35, 1.12, 3),
    7: Difficulty(1.35, 28, .07, 2.50, 1.14, 3),
    8: Difficulty(1.55, 32, .06, 2.65, 1.16, 4),
    9: Difficulty(1.75, 36, .05, 2.80, 1.18, 4),
    10: Difficulty(2., 40, .04, 3., 1.20, 4),
}
DEFAULT = Difficulty(0, 0, 0, 2, 1, 0)
