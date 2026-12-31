# Moss Court background review

Double-click [Run Game.bat](../Run%20Game.bat) on Windows, then select Classic Mode. The launcher uses an existing Windows virtual environment and opens an unranked development session. The required launch command remains `python3 pac-man.py config.json`.

Edit [visual_settings.json](../visual_settings.json) while Classic Level 1 is running, then press **F5**. Press **F8** to compare with the plain background or **F11** to toggle fullscreen. The engine keeps the current position, score, lives, and maze.

| Environment setting | Effect |
| --- | --- |
| `enabled` | Show or hide the woodland image. |
| `fit` | `cover` fills the board panel and can trim its outer scenery. `contain` shows the whole artwork and leaves bands where its proportions differ from the panel. Both maintain its aspect ratio. |
| `anchor_x`, `anchor_y` | Align the image within unused or cropped scenery from 0 to 1. These change background placement only. |

The runtime PNG is a byte-for-byte copy of the supplied file. Software resampling builds a cached display raster. Maze fitting, depth sorting, and the HUD continue independently. The modular-surround draft remains in checkpoint `0c9670b`.

## Lighting controls

The `lighting` section of `visual_settings.json` updates with **F5** in the development launcher. These values apply to Classic Level 1. Each effect has its own toggle.

| Group | Editable values |
| --- | --- |
| `contact_shadows` | `enabled`, `opacity` from 0 to 0.80, and `size` from 0.55 to 1.50 times the default footprint. |
| `wall_shadows` | `enabled`, `opacity` from 0 to 0.65, and `softness` from 0.16 to 0.85. Higher softness spreads the cast over more of the floor. |
| `ambient_occlusion` | `enabled` and `strength` from 0 to 0.65 for the tight shading at wall bases and corners. |
| `ambient` | `enabled` and `brightness` from 0.75 to 1.00 for maze stone and floor. The woodland art keeps its original colors. |
| `torch` | `enabled`, `radius` from 0.50 to 2.50 corridor widths, `intensity` from 0 to 0.60, and `color` as a list of three RGB values from 0 to 255. The existing flames keep their animation. |
| `gems` | `shadows` and `glow` toggle the two effects independently. `glow_intensity` ranges from 0 to 0.25. |

## Four-sided boundary controls

Classic Level 1 loads the supplied arch-free woodland background and the supplied mossy stone entrance. The old look is available for review. Set `boundary.enabled` to `false` in `visual_settings.json` and press **F5**. Set it back to `true` to restore the integrated facade and its single entrance. This also switches the backdrop to the matching version for each comparison.

| Setting | Effect |
| --- | --- |
| `enabled` | Selects the integrated boundary or the old frame. |
| `columns` | Toggles the additional north-facade piers. The four original corner pillars stay visible. |
| `foliage` | Toggles the vegetation attached to the perimeter joins. |
| `variation_seed` | Changes the deterministic surface variants, from 0 to 9999. |
| `arch_scale` | Chooses among the baked arch sizes from 0.70 to 1.00 of the authoring target. The renderer chooses a smaller approved size when required to fit above the maze. |

The corrected backdrop is copied byte for byte from `experiments/source_assets/woodland_background.png`. The arch is extracted from `experiments/source_assets/woodland_wall.png.png` and resized offline to the prepared tile scales. The gameplay mockups are visual references. Rebuild the boundary art with `python tools/bake_moss_boundaries.py` in the development environment.
