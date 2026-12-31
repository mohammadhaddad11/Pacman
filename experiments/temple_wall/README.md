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


## Classic Level 1 preview

From the repository root, with the game's Python environment active, enable the Blender wall atlas and launch Classic at 1920×1080.

```powershell
$env:RELIC_BLENDER_WALL_PREVIEW = '1'
python pac-man.py config.json
```

To return to the regular renderer, remove the flag with `Remove-Item Env:RELIC_BLENDER_WALL_PREVIEW` and relaunch. The preview uses the full-HD 11×7 Moss Court path. It retains the same 124×74 camera, maze and actor depth order. The wall art is drawn 29 px forward from its socket anchor to allow room for pickup silhouettes. The preview uses two carved corners and one cyan corner in the seed-42 layout.

Rebuild the 15 plain topology masks and eight engraved elbow variants with these commands.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --python-exit-code 1 --python 'prototypes/temple_wall/bake_maze_modules.py' -- 'prototypes/temple_wall/temple_wall_refined.blend' 'dist/blender-wall-preview'
python prototypes/temple_wall/pack_maze_modules.py dist/blender-wall-preview app/art/blender-wall-preview
```

The bake uses the saved wall meshes, links instances into editable socket collections, and changes only the module dimensions needed to fit each connection. It slightly enriches the moss, worn-edge tones and cyan emission in the baked project. The saved straight-wall project remains the source file. Review the captured gameplay frame in [screenshots/blender-wall-preview](../../screenshots/blender-wall-preview/classic-level-1.png).


## Procedural 2.5D preview

Enable this separate experiment in the game's Python environment and enter Classic at 1920×1080.

```powershell
$env:RELIC_PROCEDURAL_WALL_PREVIEW = '1'
python pac-man.py config.json
```

Remove the flag with `Remove-Item Env:RELIC_PROCEDURAL_WALL_PREVIEW` and relaunch to return to the existing renderer. This preview uses the native 11×7 Moss Court path at 124×74 px per cell. Its palette is a separate page of sampled stone surfaces and small details. Rebuild it with `python prototypes/temple_wall/bake_surface_components.py`.

The renderer merges legal collinear edges into runs and assigns a single shared footprint to each elbow, tee, or crossing. Each run owns its coping courses. Exposed southern boundaries carry masonry faces and true terminals use their own course proportions. East- and west-facing planes project edge-on at this camera angle. Carvings are selected from corner masks and ivy is placed independently. The stone planes are packed per ground depth during maze preparation and use the same depth sort as actors and pickups. Wall art has a 58 px visual rise and 27 px screen registration offset for pickup visibility. The collision graph continues to come from the assigned maze provider.

Full-resolution gameplay captures are available for [seed 42](../../screenshots/procedural-wall-review/seed-42.png), [seed 137](../../screenshots/procedural-wall-review/seed-137.png), and [seed 31415](../../screenshots/procedural-wall-review/seed-31415.png).


## Native Blender component study

With the procedural renderer active, set both component flags to review the varied caps in the center-left section of the full-HD 11×7 Classic scene.

```powershell
$env:RELIC_PROCEDURAL_WALL_PREVIEW = '1'
$env:RELIC_BLENDER_COMPONENT_PREVIEW = '1'
$env:RELIC_VARIED_CAPSTONE_PREVIEW = '1'
python pac-man.py config.json
```

Remove the varied-capstone flag and relaunch to review the previous Blender component page. Remove the Blender-component flag to return to the flat procedural atlas, or remove all three to return to the normal renderer.

The short, medium, and long shapes are meshed separately at their actual world dimensions and rendered at 124×74 px per cell. Both capstone rows use one set of longitudinal segment boundaries. Independently rendered halves leave real gaps along the center and across each pair. The wall width and rise carry over, and only the face courses stagger their joints. Recessed inscriptions sit in full-width corner stones. The pack covers the sampled section on seeds 42, 137, and 31415. Missing parts in other layouts fall back to procedural surface art.

To rebuild the native sprite page and editable review project, run these commands from the repository root.

```powershell
python prototypes/temple_wall/prepare_component_review.py plan dist/color-anchor-sample
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --python-exit-code 1 --python 'prototypes/temple_wall/bake_native_components.py' -- 'prototypes/temple_wall/temple_wall_refined.blend' 'dist/color-anchor-sample'
python prototypes/temple_wall/prepare_component_review.py pack dist/color-anchor-sample
```

See the [1× comparison](../../screenshots/paired-capstone-review/comparison-native.png) and the [complete-level review](../../screenshots/stone-color-review/full-level.png). The complete-level frame uses a separate review atlas prepared with `--full-board`. The playable flags continue to select the local sample.
