"""Verify background fit and color sampling independently of the maze."""
from pathlib import Path

from app.visual_settings import read
from app.woodland_background import placement, resample


def test_fit_preserves_proportions_inside_either_panel() -> None:
    """Contain keeps all artwork; cover spans the panel without stretching."""
    original = 1672, 941
    for w, h in ((1360, 666), (1920, 978), (960, 498)):
        for contain in (False, True):
            (sw, sh), (x, y) = placement(original, (w, h), contain, (.5, .32))
            assert abs(sw*original[1]-sh*original[0]) <= sum(original)
            if contain:
                assert x >= 0 and y >= 0 and x+sw <= w and y+sh <= h
            else:
                assert x <= 0 and y <= 0 and x+sw >= w and y+sh >= h


def test_fit_keeps_uniform_color_and_exact_pixels_at_native_size() -> None:
    """Check both the software sampling path and the native-size fast path."""
    rgb = bytes((73, 131, 207))*4
    assert resample(rgb, (2, 2), (2, 2)) == rgb
    assert resample(rgb, (2, 2), (7, 3)) == bytes((73, 131, 207))*21


def test_visual_configuration_accepts_background_settings(
    tmp_path: Path,
) -> None:
    """Reload fit and clamp the independent background alignment."""
    path = tmp_path/"visual.json"
    path.write_text('{"environment":{"fit":"contain","anchor_x":2,'
                    '"anchor_y":-1,"enabled":false}}', encoding="utf-8")
    settings = read(path)
    assert settings.contain and not settings.enabled
    assert settings.anchor == (1., 0.)
