"""Project square maze cells through one elevated frontal camera."""

SQUASH = .64
HEIGHT_SCALE = .76


def project(row: float, col: float, z: float = 0) -> tuple[float, float]:
    """Map a ground point and visual elevation to normalized screen units."""
    return col, row*SQUASH-z*HEIGHT_SCALE
