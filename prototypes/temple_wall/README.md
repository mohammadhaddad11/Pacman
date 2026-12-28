# Procedural temple wall review

The revised straight wall follows the interior masonry between the two engraved caps in the lower middle of `Assets/lvl1/pac1.png`. Two courses of short, staggered ashlar support the close-set split coping. Angular chamfers and localized chisel nicks catch the light, and the recessed end frames carry a raised stone mark and a cyan inlay. The material and lighting pass uses layered bump, irregular mineral tones and grazing highlights. A joint moisture mask controls the moss, and warm light on the coping falls off into olive-brown contact shadows.

| Review file | Contents |
| --- | --- |
| `temple_wall_refined.blend` | Editable straight wall, materials, four-light rig and calibrated camera |
| `straight_reference_comparison.png` | Side-by-side comparison with an enlarged crop from `pac1.png` |
| `straight_refined_rgba.png` | 2060 × 690 transparent close-up |
| `straight_refined_124x74.png` | 412 × 138 transparent preview. View at 100% zoom. |

The straight still spans three cells, with a nominal cap width of 0.59 cells. The roughly 62 px rise, mesh coordinates, topology, square engravings, and camera match the preceding revision. The camera elevation is 36.64°. +X projects 124 px right per cell, and −Y projects 74 px down per cell on the ground. The high-resolution PNG uses an integer 5× render scale. The comparison crop is the rectangle `(450, 555, 782, 682)` in the 1672 × 941 reference. The two views are scaled to comparable wall spans in the panel.

Run from the repository root in PowerShell.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --python-exit-code 1 --python 'prototypes/temple_wall/generate_temple_wall.py'
```

The command relights the saved straight-wall project in place. Options after `--` accept `--source` for a different saved wall, `--output` for another output directory, `--scale` and `--samples`. Defaults are the adjacent project and script directory, 5×, and 48 Cycles samples. If the adjacent project is absent, the script builds a procedural straight-wall study. The generator renders the revised straight wall only. The initial straight and corner previews are archived alongside it and in checkpoint `a938daa`.
