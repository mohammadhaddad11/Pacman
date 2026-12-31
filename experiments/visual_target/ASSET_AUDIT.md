# Moss Court · source audit

The 17 supplied PNGs were inspected before building the scene. The warm stone example guided the palette. The three flattened scenes provide visual direction only. None supplies playable pixels. The four enemy concept sheets and the boss illustration are unnecessary for this room.

## What the source sheets support

- `blocks.png` (1536 × 1024) has nine floor swatches, one ivy-covered horizontal wall, two elbow views, junctions, decorated pillars, two arch designs, braziers and pots. It supports the floor, horizontal masonry and architectural props. Vegetation is painted into the stone surfaces.
- `blocks2.png` (1536 × 1024) provides an alternative, darker masonry family. Its metal bands and lighting differ from the mossy sandstone.
- `Player/normallink.png` and `Bokoblin.png` (1774 × 887 each) have isolated directional poses. `slime gums.png` (1536 × 1024) has gems and a distinct blue crystal slime. These are sufficient at the intended display scale. The poses have a lower viewing angle than the ground.
- The source kit lacks a complete matched set of wall turns, long vertical runs and independently placeable foliage. For this study a single masonry footprint defines collision and depth. North–south caps are surfaced with supplied stone. Overlapping connections use pilasters. Attached ivy and flowering groundcover supply the planting.

## Replacement art brief

Use the following shared prefix verbatim with each row. Dimensions are delivered raster bounds at 2× display size, with transparent padding allowed outside the specified footprint.

“Original painterly miniature moss-court dungeon, hand-chipped buff sandstone over cool umber masonry, restrained olive moss, soft diffuse upper-left light. Orthographic elevated camera looking north and down 37 degrees from horizontal. World east runs exactly screen-right, north exactly screen-up. No horizontal convergence, yaw, diamond grid, outlining, cast shadow, flame light, lettering or framing. Transparent PNG, centered, straight-on.”

| Requested file(s) | Size in pixels | Append to shared prompt |
| --- | --- | --- |
| wall_ns.png | 104 × 270 | One continuous north–south wall spanning one 288-unit cell, cap 88 units wide, projected run 172 px, vertical rise 84 px. Three staggered capstones, flush north and south sockets. Show the south face. |
| elbow_ne.png, elbow_nw.png, elbow_se.png, elbow_sw.png | 220 × 216 each | Make one L-shaped masonry elbow. From the center, extend arms 144 world units in each of the two compass directions in the filename. Cap width 88 units, vertical rise 84 px, flat continuation sockets. Bond stones around the corner. For each deliverable render the specified orientation afresh with the same light. |
| floor_flagstone_01–04.png | 288 × 172 each | A seamless projected cell of 8–12 irregular rectangular paving stones. Keep all four edges flush and match the neighbors. Variants in order: clean slate, hairline cracks, narrow moss joints, worn buff mineral deposits. No tile frame, raised rim or wall. Opaque pixels edge to edge. |
| ivy_trail.png | 112 × 140 | One rooted cluster emerging from a 70-pixel ledge and cascading down a wall face. Three leaf sizes, sparse branching tips, no stone included. |
| fern_clump.png | 140 × 100 | One low radial fern growing from a single visible basal rosette, bottom-center ground anchor, loose asymmetrical silhouette, muted olive tips. |

A seamless floor family and free vegetation are polish gaps. The prototype can exercise movement and depth with the supplied floor swatches and attached vegetation. The packaged art has no verified redistribution license.
## Prototype treatment and remaining differences

The study uses supplied grain on newly beveled flagstones, pillar cap material on north–south runs, and complete source sprites for horizontal walls, architecture, actors and gems. The small flowering plants are original offline-painted foliage studies. Three variants supplement the supplied ivy. Contact shading and local amber light are baked separately. The player receives the same screen-space light as the room.

Compared with the warm reference, north–south caps and pilaster joins look more regular, the floor has less erosion and debris, and vegetation forms smaller clusters. The player poses show less of the head and shoulders from above. The light pools soften with distance but moving directional shadows remain absent.

## Run and review

From the repository root on Windows, run `.venv\Scripts\python prototypes\visual_target\court.py`. Use the arrows or WASD to move and Escape to exit. The eight gems and two monsters are stationary set dressing.

The PNG and H.264 video are native 1120 × 832 Pygame frames. The video uses scripted input through the keyboard movement, collision and rendering functions. For re-export use `--capture` (capture-only dependency: imageio-ffmpeg). Runtime needs Pygame CE and the baked directory. Regeneration uses Pillow, Pygame CE, the original local sheets and Windows Arial via bake.py.

## Supplied test kit — second visual review

The default prototype now reads `replacement/`. Run `court.py --original` to play the checkpoint version. Both use the same pose, static entity anchors, collision layout, floor, contact shading, light map and HUD. The [native-size comparison](comparison.png) places the two complete frames side by side. The left frame was verified pixel-identical to the saved original.

- `Assets/walls.png` is a 1536 × 1024 RGBA sheet with six usable pieces. The preview backdrop has near-zero alpha, while most stone is near 252. Offline preparation removes the faint matte and restores opaque interiors. The source vertical leg narrows toward the top. Measured cap, lip and sole edges are registered independently to parallel socket planes, preserving the straight grid. Stone courses consequently look shallower than on the source sheet.
- The north–south master is 104 × 270, with an 88-pixel cap, 172-pixel run and 84-pixel rise at double resolution. All four elbow masters are 220 × 216 with half-cell sockets. Eight connections use the supplied elbows instead of the earlier joint-covering pilasters. The two freestanding center-wall pillars remain. Straight edges are shortened by a half cell wherever an elbow supplies that span.
- `Assets/Bokoblin2.png` is a 1774 × 887 RGBA sheet. All four directions and both pose rows were cropped with one uniform scale of 0.225. Each occupies a transparent 128 × 92 canvas with its floor anchor at (64, 92). Idle poses straddle the anchor with both feet. Stride poses register the supporting sole. The scene displays the front idle pose at its original floor point (826, 566).
- Run `prepare_replacement.py` to rebuild the kit and `compare.py` to verify and export both views. The cap coverage check samples 100,044 pixels across every wall run, including the straight and elbow joins. All meet the alpha threshold of 128. Sprite preparation also checks pose bounds, transparency and sole placement. These checks establish continuity of the stone coverage; individual mortar lines and painted moss can change at sockets.

## Floor, foliage and camera review

The default prototype now loads the [scenery review frame](scenery/moss-court.png). Use `--walls-only` for the preceding wall-and-brute version or `--original` for the first version. Both earlier frames were rerendered and matched their saved PNGs pixel for pixel.

The four panels in wall1.png supply clean, cracked, mossy and mineral-stained paving. The opaque 288 × 172 masters retain the source stone shapes. A shared edge profile and narrow mortar bed connect the panels. All 16 ordered pairings passed exact RGB comparisons on both axes at 288 × 172 and 144 × 86. Staggered row origins, seeded variant selection, reduced immediate repeats and edge-weighted moss vary the installation. All four source panels share the same underlying stone layout, so some repeated shapes remain visible.

The top four cutouts in addons.png supply trailing vines and the bottom four supply rooted plants. The sheet was split at y=550 to preserve the vine tips. Sixteen placements attach to walls or root in already blocked ground. The runtime reuses the established wall and brute sprites, depth order, collision, original ground shadow mask and lighting.

[Separate player study](scenery/player-study.png): the three rows show the existing player, player1.png with sword drawn and player2.png with sword stowed. The columns compare all four facings in idle and step poses at one ground point under the same light. Both elevated sheets expose more of the cap crown and shoulders and shorten the apparent torso compared with the existing poses. Their apparent camera angles are similar to each other. An exact elevation cannot be recovered from these cutouts. The existing player remains the default. Run `prepare_scenery.py` to repeat preparation, checks and both captures.

## Classic stage-one asset use

The playable pilot uses the approved four floor variants, directional wall sockets, trailing and rooted plants, crystal slime and hammer brute. The four engine enemies alternate these two silhouettes. Gold crystals identify corner relics. Both elevated sheets supply four facings and two walking poses. Player 2 carries the stowed sword and Player 1 draws it for Super Gum power. The local bake_classic.py script builds the app's scale-specific atlases from these registered assets.
