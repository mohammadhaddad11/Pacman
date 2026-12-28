# Procedural temple wall prototype

The reference is the interior masonry in `Assets/lvl1/pac1.png`. The project uses original mesh geometry and procedural materials. It requires Blender and has no external texture dependencies.

Open `temple_wall.blend` in Blender. The **01 Straight** and **02 Corner** scenes expose the separate stone meshes, carved capstones, plants, materials and light rigs. The **03 Native scale preview** scene links the same masonry for a side-by-side review.

- `straight_rgba.png` is 2060 × 590.
- `corner_rgba.png` is 1640 × 1260.
- `preview_124x74.png` is a 756 × 244 canvas rendered at game scale. View it at 100% zoom.

The camera maps +X to screen-right at 124 px per world unit and −Y to screen-down at 74 px per unit on the ground, matching `app/wall_runs.py`. Its orthographic elevation is 36.64°. Nominal cap width is 0.59 cells, and the wall rises about 44 px above its ground anchor. The straight covers three world cells. The 90-degree return covers two in each direction along its centerlines. The camera and its ground registration are recorded in each scene. The transparent high-resolution PNGs use a 5× integer render scale.

Run the generator from the repository root in PowerShell.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --python-exit-code 1 --python 'prototypes/temple_wall/generate_temple_wall.py'
```

Arguments after `--` accept `--output`, `--scale` and `--samples`. Defaults are the script directory, 5× and 32 Cycles samples. The preview always renders at native scale with at least 48 samples.
