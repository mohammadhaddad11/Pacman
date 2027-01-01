# Development status

Updated 2026-12-24. **M1–M3 are complete. The Moss Court foundation is approved. The playable Classic pilot awaits review.**

## Player equipment correction

The supplied corrected column 4 replaced the normal rear idle and walking frames (`player230` and `player231`) in 34 Moss Court base and actor atlases. Original crop boxes, foot anchors, atlas metadata and timing are unchanged. Every RGBA pixel outside the patched rectangles, including all Super Gum frames, matched the previous atlases. Both source sheets were left intact. Native Windows rendering verified both normal and both Super Gum rear poses. The merged source and diagnostic screenshot are under `artifacts/previous-dist/equipment-review/`.

## Moss Court woodland background review — 2026-12-26

The supplied scenery-only PNG is the current backdrop, drawn behind the live maze. Its runtime copy matches the original bytes. Background alignment and aspect-preserving fit are configurable in `visual_settings.json`; F5 reloads and F8 toggles it in the unranked Windows launcher. The prepared surround draft remains in checkpoint `0c9670b` and is not used. Woodland environment approved. Native Windows captures verified the 11×7 and 17×10 layouts at 1360×768 and 1920×1080, with identical maze placement across a reload. F11 round-trip passed, and the full suite passed 62 tests.

## Classic Level 1 maze progression and sprite-sizing review

- The shipped config specifies 11×7, 13×8, 15×9 and 17×10 campaign groups. The assigned mazegenerator 2.1.0 wheel generated and validated each configured stage. It omits its decorative 42 pattern on smaller boards. The adapter still uses the supplied walls and passes `perfect=False`.
- Moss Court now draws trimmed actor sprites from separate size-specific atlases. One uniform family scale preserves the existing animation poses and feet anchors. Live targets are 1.80× for player and hammer brute and 1.10× for slimes, relative to a clear corridor. Guardian, horned beast and boss targets are recorded for later levels. F11 uses the full desktop with the same fixed board fit.
- Matched before/after Windows captures exercise the 11×7 and 17×10 boards at 1100×740, 1360×768 and 1920×1080. The silent recording shows the player move from behind to in front of a wall. Evidence and the playable 17×10 config are in `artifacts/previous-dist/scale-review/`.
- 59 tests passed, including original movement, wall and contact tests and new progression, actor-overhang and viewport checks. Scoped Flake8 and mypy passed. Awaiting visual approval. No renderer rollout to later stages.


## Classic Level 1 viewport review

The Classic pilot now sizes the board from the window and the current maze, with a compact HUD and footer. It picks an existing baked atlas that contains the whole maze, including the outer masonry. The render origin stays fixed during movement. Other stages and Adventure keep their current sizing.

- Windows SDL capture used the same assigned-package seed and starting move. The original window was 1100×740 with 64 px tiles. The responsive capture was 1360×768 with 80 px tiles.
- Fit checks covered all 247 configured dimension pairs at 960×600, 1100×740, 1360×768 and 1920×1080. Render checks exercised 9×7, 15×11 and 27×19 with actual atlas bounds. All 58 tests passed.
- Source checks passed for the four viewport files. Existing unrelated draft files still have workspace-wide Flake8 and Mypy diagnostics. The original core is unchanged.
- See `artifacts/previous-dist/viewport-review/` for the before and after PNGs and the seven-second silent gameplay capture. Awaiting visual approval before applying this to more stages.

## Playable Classic pilot — awaiting review

Classic stage one renders the approved Moss Court art over the assigned generator's actual wall edges. The normal configuration produced 15 × 11 cells, four enemies, four relics and 142 ordinary gems. The stowed-sword sheet serves normal play and the drawn-sword sheet follows the engine's power timer. The other stages and Adventure continue through their existing renderer.

A scripted keyboard run in the normal fixed-step application loop cleared the level without cheats and entered stage two with 1,620 points and two lives. The [full frame](../artifacts/screenshots/moss-classic/classic-level-1.png) and [12.6-second recording](../artifacts/screenshots/moss-classic/classic-level-1.mp4) are 1100 × 740. The recording was decoded and checked at 378 frames, 30 fps. Pytest passed all 56 tests. Mypy passed on 38 files. Repository Flake8 reports the prior E501 in tools/bake_geometry.py line 26. Broader rollout awaits user review.

## Isolated visual target — earlier approval evidence

Moss Court is a standalone 7 × 7 Pygame CE study. The [source audit and instructions](../experiments/visual_target/ASSET_AUDIT.md), [full-resolution frame](../experiments/visual_target/moss-court.png) and [5.5-second recording](../experiments/visual_target/occlusion.mp4) are ready for review. The central wall hides the legs on the rear pass. The character draws over its face on the return pass.

The full suite passed 56 tests. The mandatory Mypy command passed on 33 files. Prototype Flake8 passed. Repository Flake8 has one pre-existing E501 in tools/bake_geometry.py line 26. Visual approval is the next decision before integration or resuming M4.

## M3 verified evidence

| Check | Actual result |
| --- | --- |
| Settings and launch | Tested one-argument enforcement, missing and malformed files, invalid encoding and nested malformed input, comments, inheritance, unknown keys and safe defaults. |
| Shared Classic rules | Tested buffered turns and interpolated motion, wall blocking, single-hit life loss and center respawn, collectible scoring and ordering, timed power, ghost pursuit/retreat and reappearance, pause and timeout, and the six review commands. Fixed frightened ghosts taking a worse path because the previous cell was excluded. |
| Ten-stage progression | A scripted player cleared every ordinary gem on all ten assigned-package boards through regular movement and collected a victory with retained lives and score. Invincibility and enemy freeze were enabled for this deterministic review run. |
| Screen and score flow | Verified both result screens, name editing, persistent ranked scores, top ten and tie order, corrupted file recovery, and safe write failure. Verified launch and rendering with Adventure imports blocked. |
| Native Windows SDL | All seven screen/event-loop tests passed. Captured menu, instructions, Classic, pause, loss, victory and highscores in `artifacts/previous-dist/classic-m3/`. Inspected the pause, result and score screens. |
| Lint and tests | Required Flake8 and Mypy commands passed. Mypy checked 25 first-party source files. Full pytest run passed 53 tests. |

The [asset backlog](missing_assets.md) now includes per-object directions, states, frame counts, dimensions, style, filenames, priority and existing fallbacks. Smooth movement already follows the simulation. The manifest-driven clip resolver and fallback playback are designed for M4.

## M2 verified evidence

| Check | Actual result |
| --- | --- |
| Assigned dependency | Repacked the supplied `Pacman.whl/` directory as `mazegenerator-2.1.0-py3-none-any.whl` using `wheel pack`. All six archive entries match the supplied bytes. Installed the rebuilt wheel offline in the Windows virtual environment. |
| Adapter contract | Uses the package's public constructor with `perfect=False` and reads its `.maze` property. Missing dependency, invalid output and generation failures are checked. The fixture remains explicit. |
| Seeds and geometry | Passed 988 generated boards across all 247 configured dimension pairs using four seeds (0, 1, 42 and 2⁶³−1). Verified connected corridors, borders, reciprocal walls, four corners and central spawn. 280 boards used an alternate equally central cell. The package emitted 428 informational notices about small boards omitting its decorative pattern. |
| Core and Classic launch | Fixed first-stage seeds (including zero), randomized later maze selection, blocked movement and legal movement pass tests. On native Windows SDL, the normal entry point accepted queued input, moved the player, collected a gem for 10 points, rendered the board and exited through its window event loop. |
| Required Flake8 | Passed `flake8 .`. The supplied external package directory is excluded from project lint. |
| Required Mypy | Passed the subject flags on 22 first-party source files. |
| Pytest | 19 passed with the assigned wheel installed. |

## Earlier baseline evidence

- M1 read Pacman.pdf v1.0.0, inventoried 11 source images and established the milestone workflow at `93f6be9`.
- Earlier Windows movement, collection and pause smoke checks exercised both modes against the sibling `mazegen` 0.1.0 package. Earlier stage screenshots in `artifacts/screenshots/` come from that run and programmatic stage advancement. M2 produced a separate Classic screenshot at `artifacts/previous-dist/classic-m2.png` against the assigned dependency.

## Implemented, pending acceptance

- Adventure viewport, prepared atlases, ten theme records, special enemy attack plans and optional periodic floor/dart traps exist. Their complete visual and gameplay acceptance is pending.
- The root packaging script now accepts the assigned wheel name. Release build, clean install and launch are pending M9.

## Remaining limitations

- Graphics comparison started against official MLX CLXV 2.5. Atlas clipping, copy and alpha behavior, campus MLX version and Fedora Wayland still need verification.
- Fedora/GNOME play, an unassisted campaign playthrough, release installation and Adventure visual and attack/trap acceptance remain open.
- Team logins, artwork redistribution rights and publication authorization remain outstanding.

## Next milestone

**M4 — Adventure renderer and reference level.** Implement and test manifest-driven timing and static fallbacks with the current sprites, review paint ordering and MiniLibX equivalents, and inspect Forest Sanctuary.

## Moss Court replacement-art review

The two new test sheets are applied in the isolated prototype. Both versions are playable. See the [matched comparison](../experiments/visual_target/comparison.png) and [updated asset audit](../experiments/visual_target/ASSET_AUDIT.md). Eight turns use the four supplied elbow orientations. The original frame matched the saved checkpoint pixel for pixel. Geometry, alpha and pose-anchor checks passed. The full suite passed 56 tests, Mypy passed on 35 files and prototype Flake8 passed. Repository Flake8 still reports the pre-existing line-length error at tools/bake_geometry.py:26. M4 remains paused for visual approval.

## Moss Court floor and foliage review

The isolated prototype now renders supplied flagstones and foliage with the approved-for-testing wall and brute kit. See the [updated scene](../experiments/visual_target/scenery/moss-court.png) and [separate player camera study](../experiments/visual_target/scenery/player-study.png). Four master tiles passed all pairwise seam checks on both axes at master and display resolution. All 16 vegetation anchors are on blocked ground. Wall continuity passed, and both previous prototype frames still reproduce exactly. The suite passed 56 tests; Mypy passed on 36 files and prototype Flake8 passed. Repository Flake8 retains the prior E501 at tools/bake_geometry.py:26. M4 remains paused for visual approval.

## Keyboard Cheat Mode

Implemented and verified the configurable F3 toggle, number-row and keypad shortcuts, compact HUD feedback, and level selector for the shared game engine. Settings saves the activation key beside the highscore file and can restore F3. Cheat effects clear on deactivation, naturally earned Super Gum time is retained, and assisted runs remain ineligible for highscore submission.

- Passed 65 tests with Pygame CE and the assigned maze generator on Windows. Coverage includes every shortcut, key repetition, binding conflicts and persistence, level changes, effect cleanup and score denial.
- Flake8 and Mypy passed on all six changed Python files. Repository-wide Flake8 reports existing findings in the visual tools. Repository-wide Mypy encounters duplicate capture modules under `artifacts/previous-dist/` and reports an existing type error in `bake_polish.py` when `artifacts/previous-dist/` is excluded.
- Captured and checked the 1100x740 Settings and Instructions screens and a 27-second Classic gameplay recording in `artifacts/previous-dist/cheat-mode/`.
- M4 remains paused.

## Fullscreen and Cheat Bar

Fullscreen is the startup default on desktops that can fit the 1100x740 fixed interface. F11 toggles the display mode on any screen. The responsive Moss Court board still fits the native viewport and the fixed-layout screens are centered at their existing size.

The Cheat Bar uses the existing footer and shows shortcuts 0 through 9, the configured activation key, green ON states, and brief feedback after one-shot actions. Showing it preserves the maze bounds, scale and projection and leaves gameplay running.

- Passed 69 tests, including footer fit at 960x600, 1360x768 and 1920x1080. Verified native Windows fullscreen launch and an F11 round trip at 1920x1080.
- Flake8 and Mypy passed on the four changed Python files. Repository-wide commands still report the visual-tool and generated-capture diagnostics recorded above.
- Review screenshots are in `artifacts/previous-dist/cheat-bar/`. M4 remains paused.

## Moss Court lighting review

Classic Level 1 now uses cached ambient shading, wall casts and localized torch pools on stone and floors. Actor and collectible contact shadows and optional gem halos use the existing ground-sorted pass. The woodland image, maze fit, sprites, animations, HUD and gameplay remain as approved. Development F5 reloads the lighting settings without resetting the engine.

- Passed 71 tests. Scoped Flake8 and Mypy passed. Repository-wide commands still report the visual-tool and generated-capture diagnostics listed above.
- Captured matching before-and-after frames at 1360x768 and 1920x1080 for 11x7 and 17x10 mazes. The comparison verified identical maze data, camera fit and actor positions. Exported full-resolution frames and a comparison sheet in `artifacts/previous-dist/moss-lighting/`.
- In the four paired Windows render benchmarks, median frame time went from 2.98–5.44 ms to 3.51–6.59 ms. Each pair uses 200 measured frames per version after warm-up, with presentation and simulation excluded. First-draw times and p95 are recorded in `artifacts/previous-dist/moss-lighting/performance.md`.
- Awaiting visual approval. M4 remains paused.

## Moss Court four-sided boundary review

Classic Level 1 replaces the old exterior wall sprites with modular temple masonry at the north, separate rocky profiles at the east and west, and low stone coping at the south. The original four corner pillars connect the runs. The corrected supplied backdrop retains its two waterfalls and contains no arch. A single supplied woodland arch fits the north boundary using prepared size variants. The perimeter uses the installed generator's actual edges, and the viewport and engine snapshot stay independent of the art. F5 can restore the old comparison via `boundary.enabled`.

- Passed 73 tests. Scoped Flake8 and Mypy passed. Repository-wide checks retain the existing visual-tool and generated-capture diagnostics.
- Verified matching 11x7 and 17x10 layouts at 1100x740, 1360x768, and 1920x1080. Paired renders detected no newly obscured gems. Saved complete frames, side details and four corner comparisons in `artifacts/previous-dist/moss-boundary/`.
- Cached median render time was 2.96–6.80 ms after the change. The per-scene median difference ranged from −0.07 to +0.10 ms. Paired p95 and first-draw timings are in `artifacts/previous-dist/moss-boundary/performance.md`.
- Bespoke cliff and coping art remains optional. The asset backlog records source dimensions and anchors. Awaiting visual approval before applying boundaries elsewhere.

## Classic Level 1 temple composition study

The first modular placement was visually rejected. The replacement is an isolated 1920×1080 prototype using the seed-42 external 11×7 maze. It measures all facade, statue, cascade, pool and stair rectangles before selecting the native projection scale. The assembled temple measures 1877×920 pixels within the 1920×978 playfield. Each statue niche is 396 pixels tall against the 149-pixel standing player sprite. The foundation and waterfalls use the supplied RGBA sheets. The approved reference is only a visual guide.

- Full-resolution frame and gameplay recording are in `artifacts/screenshots/moss-court-prototype/`. The unassisted route visits every corner, both side lanes, the gate and south approach. The recording contains 356 frames at 30 fps.
- The prototype takes an immutable snapshot from the existing engine and uses the game renderer for internal walls, floor, actors, gems and HUD. The capture asserts snapshot equality. The existing suite passed all 73 tests and the prototype passed scoped Flake8 and Mypy. Repository-wide Flake8 still reports five earlier diagnostics, and repository-wide Mypy stops on duplicate capture modules in dist.
- Visual approval is pending. The revised composition is available only through the full-HD prototype. The next step after approval is live integration and adaptive viewport verification.

## Classic Level 1 interior wall review

The 1920×1080 Classic Level 1 view uses the approved temple registration and the assigned 11×7 maze. Its new sockets follow the existing north/east/south/west node masks. The floor, actor, pickup and HUD passes use the existing game assets. A frozen-frame comparison reproduced the entire approved prototype in original-wall mode. The new screenshot is pixel-identical to that comparison outside the maze floor.

- Calibrated 15 connection masks, straight runs, terminals, a U-turn, contact shadows, and walking player silhouettes on both sides of a wall. At the 124×74 projection the cap is 50 pixels across. A 50-pixel face hid too much of some gems, so the final rise is 45 pixels. The new regression checks that each pickup retains at least 25% of its opaque area against foreground stone at the lowest animation position.
- Review media is in `artifacts/screenshots/interior-wall-review/`. The two 1920×1080 recordings follow the same unassisted route, collect all four corner relics, and finish with 1,230 points and three lives. Both decoded in full at 356 frames and 30 fps.
- Launch the normal game in full HD and choose Classic. To compare on Windows PowerShell, set `$env:RELIC_ORIGINAL_INTERIOR='1'` before launch. Remove the environment variable and restart to restore the new stone.
- Scoped Flake8 and Mypy passed. Repository-wide Flake8 reports the five existing diagnostics in animation and visual tools. Repository-wide Mypy stops at duplicate capture modules under dist. Visual approval is pending.
- Final full-suite run passed all 74 tests in 49.56 seconds.

## Six-module runed stone review

Classic Level 1 at 1920×1080 now reads the runed stone atlas baked from the supplied `experiments/source_assets/lvl1/final_blocks.png`. The six full-resolution transparent cutouts are in `experiments/visual_target/runed_walls/`. The extractor uses OpenCV and NumPy offline. The atlas builder reads the extracted PNGs and their source origins using Pillow. Runtime uses the existing Pygame atlas blits, native 124×74 projection, contact shadows, ground anchors and depth order.

- Inspected all 15 node silhouettes with connected neighbors. Verified exact RGBA agreement along all 128 compatible east/west and north/south socket pairings. A three-pixel transition beside the shared cut keeps neighboring texture samples aligned.
- Ran the normal application loop on the native Windows display, entered Classic through the menu and moved the player using a direction input. The full-screen capture shows 40 points, three lives and 68 remaining ordinary gems. The screenshot and ZIP containing the six individual transparent PNGs are in `artifacts/screenshots/runed-walls/`.
- Visual approval is pending for the full-HD level.
- All 74 tests passed. Flake8 and Mypy passed on the two changed Python files. Repository-wide checks retain five existing Flake8 findings and a Mypy duplicate-module error under dist.

## Reverted runed integration and isolated wall-run study

Restored the full-HD wall renderer from checkpoint 1c788a3 and removed the rejected runtime atlas. The restored 1920×1080 frame matches the archived pre-integration screenshot pixel for pixel.

The rejected baker sampled the multi-stone 550-pixel horizontal assembly into a 124-pixel node. It independently warped the top and face to fixed heights and blended boundary pixels. That verified local color continuity while changing the apparent block size, relief and rhythm of the masonry.

The replacement study in `experiments/visual_target/wall_run_study.py` reads the supplied six-module ZIP directly. The isolated graph covers all 15 nonempty cardinal connection masks. It uses 124×74 pixels between world grid points, 0.32 screen pixels per source pixel for the horizontal masonry, and the same scale on both artwork axes. The larger terminal source is uniformly normalized to the shaft width. Perspective compensation on the long vertical cap course removes the repeated narrowing seen in the first study render. Runs end at real topology changes. Only south-facing exposed tips receive a terminal front face.

The actual 1600×960 Pygame test-window capture is `artifacts/screenshots/wall-run-study/test-room.png`. The internal-wall target preview guided thickness and depth. This study exercises static architecture only. Approval of its visual scale and joins is pending.
- All 74 tests passed. Scoped Flake8 and Mypy passed. Repository-wide checks retain five previous Flake8 findings and the duplicate capture-module error under dist.

## Refined wall courses on Classic Level 1

The technically approved wall study now uses a 0.36 uniform source scale, up from 0.32. The original vertical perspective correction and normalized end pieces remain. Plain and carved stretches alternate by wall position, and mirrored vertical material varies moss without mirroring any runes. The layout preserves all 15 connection masks, with one shared joint per branch and the established floor projection. The refinements use the appearance of the supplied target wall preview as their reference.

Classic Level 1 at 1920×1080 uses the same course layout and a pre-baked atlas of source planes. It builds the runs from the active maze edges. The 11-pixel anchor adjustment keeps thicker walls from obscuring pickups in the lane behind, while depth and contacts still track the generated wall edges. The exterior and HUD pixel comparison and worst-case pickup visibility check passed. The layout also composed 64 seeds from the assigned package without missing regions.

Captured the refined Pygame room in `artifacts/screenshots/wall-run-study/refined-room.png` and the live Windows full-HD game in `artifacts/screenshots/wall-run-study/classic-level-1.png`. The gameplay capture shows 40 points and three lives after a normal move input. The change is pending visual approval.

## Revised ancient stone review

The 1920×1080 Classic Level 1 renderer now uses the six modules extracted from `experiments/source_assets/lvl1/final2_blocks.png`. The corrected run renderer retains the same world projection, graph-derived connectivity and depth ordering. Relative to the oversized study's source planes, the prepared vertical cap course is about 13% narrower and the horizontal wall artwork about 19% shorter. Both dimensions result from uniform artwork scaling. Plain run material can be trimmed to fit without cutting through carved runes. The joints and exposed ends use cropped artwork from the revised corner, tee and end modules.

The isolated calibration still covers all 15 connection masks. The runtime atlas composed 64 assigned-provider mazes. Captured Classic Level 1 after moving the character in a native Windows Pygame session. The review frame is `artifacts/screenshots/revised-wall-review/classic-level-1.png`. The workspace interior-wall gameplay preview served as the reference for wall mass and corridor visibility. Visual changes remain uncommitted at the user's request.
All 74 tests passed, including the full-HD exterior and HUD pixel comparison and the pickup visibility check. Changed Python files passed Flake8 and Mypy. Repository-wide checks still report the five prior Flake8 findings and the duplicate Mypy capture module under dist.

## Aged capstone and engraving review

Classic Level 1 at 1920×1080 now uses the aged slabs and engraved motifs in `experiments/source_assets/lvl1/wall test2.png`. The 124×74 projection, uniform scale, course spans, nominal thickness, face height and depth registration carry over from the revised wall renderer. The same graph logic supports all 15 masks. The cyan and X details are baked surface patches. They use the plain capstone footprint and add no height or thickness. Cyan is limited to selected terminals and the recessed square X to selected elbows.

The isolated calibration is `artifacts/screenshots/wall-run-study/aged-room.png`. The 1920×1080 review screenshot is `artifacts/screenshots/aged-wall-review/classic-level-1.png`, captured from the Windows Pygame display after normal movement. Visual approval is pending and the changes remain uncommitted.
All 74 tests passed, including pickup visibility and the pixel comparison outside the maze floor. Scoped Flake8 and Mypy passed. Repository-wide checks retain five prior Flake8 findings and the duplicate capture module under dist.

## White-background wall source review

The four supplied sheets were inspected as source artwork. The standalone 7×7 preview uses eight transparent crops, including two undecorated horizontal courses, one undecorated vertical course, four authored elbows and one exposed vertical face cropped below its engraved cap. Every extracted PNG was verified against its original RGB rectangle pixel for pixel. The standalone renderer uses a single 0.40 artwork scale and trims only course lengths at existing sockets. Engravings come directly from the four elbow images. The sheets lack T-junctions, four-way crossings and a complete undecorated vertical terminal. The 7×7 layout does not need those junctions.

The test renders all four elbows and both straight orientations before switching the same Pygame display to the existing 7×7 scene. Screenshots and the transparent PNG archive are in `artifacts/screenshots/white-sheet-wall-review/`. The floor, collision geometry, actor draw order, elevated camera and gameplay source files remain as before. The new wall set is available only via the standalone review script. Production assets remain available and no commit was created. The existing 74-test suite passed during the review, and scoped lint and type checks passed.

## Classic Level 1 source-stone preview

The separate 7×7 scene is no longer the acceptance scene. The opt-in Classic Level 1 preview uses the current full-HD temple, immutable maze edges, camera, collision grid and depth pass. In PowerShell, set `$env:RELIC_SOURCE_STONE_PREVIEW='1'` before the normal game launch. Remove the variable and relaunch to return to the existing wall renderer. Only the interior stone atlas and run layout are selected by the opt-in. No default or exterior asset was replaced.

The supplied larger stone courses are prepared at a uniform 0.50 source scale, 25 percent larger than the prior standalone study. Horizontal runs trim undecorated courses to span the existing sockets. The selected cyan and recessed square corner stones retain their original source pixels before proportional scaling. The sheets supply no T-junctions, and the two existing T-junction centers remain in the stock seed-42 maze.

Both full-HD screenshots in `artifacts/screenshots/classic-source-stone/` show one live Windows Pygame game state at approximately 0.758 seconds and 40 points. A pixel comparison verified equality outside the maze floor. The preview pickup-visibility regression, scoped Flake8 and scoped Mypy passed. Repository-wide checks retain the previous lint diagnostics. The preview remains uncommitted for visual review.
All 74 tests passed in the default configuration. The full-HD pickup and exterior regression also passed with the preview explicitly enabled.

## Paired full-level wall scale previews

The full-HD Classic Level 1 renderer now accepts `RELIC_SOURCE_STONE_PREVIEW=0.60` and `0.65` as opt-in modes. The default and the previous `1` mode remain available. Both larger pages uniformly resample the same original transparent source pixels. Continuous runs use a stable course phase tied to the maze coordinates, with mortar-break source crops and trimmed lengths at sockets. Subdividing vertical draw depth preserves source phase and lets walls occlude actors from their ground position. The supplied sheets still have no tees, so both previews retain the existing centers at the two T-junctions.

The 1920×1080 Pygame captures at `artifacts/screenshots/classic-wall-scale-review/wall-060.png` and `wall-065.png` share the same live snapshot and camera. Pixels outside the maze floor match exactly. Inspected the stock maze's nine elbows, two tees and 34 exposed ends. The nominal cap widths are 66 px and 72 px, leaving 58 px and 52 px between parallel north–south walls one cell apart. Across all 76 opening pickups, the worst-case visible fraction at the lowest bob was 62.7% and 61.9%. Across 616 standing player pose and cell samples, the minimum silhouette visible was 81.0% and 79.9%. The preview tests confirmed equality with the original snapshot. Both alternatives remain uncommitted pending visual approval.
All 74 tests passed. The specific exterior, snapshot and pickup regression passed again with each opt-in mode enabled. Scoped Flake8 and Mypy passed. Repository-wide checks retain the prior diagnostics.


## Standalone procedural temple wall review — 2026-12-28

The Blender study uses the interior walls in `experiments/source_assets/lvl1/pac1.png` as its visual reference. It includes one straight run and one 90-degree corner, with individually modeled stone, weathered materials, moss, climbing ivy, a recessed cyan square and a recessed non-glowing square with an X. The geometry and materials are original to the generator. The asset package and reproduction command are in [experiments/temple_wall](../experiments/temple_wall/README.md).

- Rendered both views in Blender 5.3.1 background mode. Reopened the saved project and verified 38 closed stone meshes, geometric relief on all three decorated stones, and the 124×74 ground projection. Checked the two high-resolution renders and the 1× preview for transparency and framing. Pygame CE loaded all three PNGs at their native dimensions.
- All 74 tests passed. Scoped Flake8 and Mypy passed. Repository-wide Flake8 reports five existing diagnostics, and Mypy stops on duplicate capture modules in `artifacts/previous-dist/`.
- Local asset checkpoint `a938daa`. Visual approval is pending before any game integration.


## Straight temple wall refinement — 2026-12-28

The revised straight wall keeps the 124×74 orthographic ground projection and the three-cell footprint. In Blender the measured cap rise was 62.27 px at native scale, up from 43.93 px (41.8%). The mesh bounds on each ground axis changed by less than 0.001 cell. The straight wall now has 26 closed masonry meshes, warmer brown-gray materials, stronger contact shading, joint moss, hanging ivy and two recessed framed engravings.

- Rendered the native 412×138 preview and 2060×690 transparent close-up in Blender 5.3.1 background mode. Reopened the saved project, verified both engravings and loaded both renders in Pygame CE at native dimensions. Inspected the 2984×674 comparison with the cropped `pac1.png` reference.
- All 74 tests passed. Scoped Flake8 and Mypy passed. Repository-wide Flake8 reports five existing diagnostics. Repository-wide Mypy stops on duplicate capture modules in `artifacts/previous-dist/`.
- Local checkpoint `9ea4552`. The straight wall awaits visual approval. Expansion to additional modules and game integration are pending.


## Straight temple wall masonry polish — 2026-12-28

Reworked the straight wall with chamfered rectangular stone, short staggered face blocks, chipped-edge highlights, warm beige and brown-gray variation, joint moss, hanging ivy, and sharper recessed frames. The cyan inner channel has a small emission increase. This revision is a standalone visual review.

- Blender verification measured the same 124×74 orthographic projection and ground registration. The mesh footprint and height bounds matched the preceding prototype to within 0.001 cell. The median front coping gap at the sampled cross-section narrowed from 4.98 to 1.78 native pixels. All 32 stone meshes are closed.
- Rendered the 2060×690 transparent close-up and 412×138 native preview in Blender 5.3.1 background mode. Both loaded in Pygame CE at their stated sizes. The 2984×674 comparison uses the same crop from `pac1.png` as the prior review.
- All 74 tests passed. Scoped Flake8 and Mypy passed. Repository-wide Flake8 reports five existing diagnostics, and Mypy stops on duplicate capture modules in `artifacts/previous-dist/`.
- Local checkpoint e697ea0. Visual approval is pending before integration.


## Straight temple wall materials and lighting — 2026-12-28

The saved straight wall was relit in place with warm grazing highlights, olive-brown contact shadows, and more contrast between the coping and lower courses. Layered bump adds stone shelves, fine eroded seams, and mineral grit. Varied mineral and weathering tones replace the uniform finish. A fragmented moss mask follows existing joint moisture.

- Blender 5.3.1 verified exact coordinate, topology, material-slot, curve and transform agreement for all 37 asset objects with checkpoint e697ea0. Camera and 124×74 ground registration matched. Both square engravings retain their saved geometry.
- Verified transparent PNGs at 2060×690 and 412×138, loaded them in Pygame CE, and inspected the comparison against the same `pac1.png` crop.
- All 74 tests passed. Scoped Flake8 and Mypy passed. Repository-wide Flake8 reports five existing diagnostics, and Mypy stops on duplicate capture modules in `artifacts/previous-dist/`.
- Local checkpoint ce19e9c. Visual approval is pending before game integration.


## Procedural 2.5D Moss Court review — 2026-12-30

The opt-in `RELIC_PROCEDURAL_WALL_PREVIEW=1` path composes continuous runs and shared junctions from the assigned maze graph. The 124×74 projection uses independent capstones, three face courses, terminal faces, sparse elbow engravings, and vegetation. Color and texture come from sampled surfaces of the previous straight-wall render. The CPU raster cache is prepared with each maze and drawn through the existing actor depth sort. See the [preview instructions](../experiments/temple_wall/README.md) and [graphics audit](graphics_compatibility.md).

- Native Windows Pygame captures exercised the actual Classic Level 1 application at 1920×1080 after movement. Seeds 42, 137, and 31415 produced distinct wall graphs and scores of 40, 10, and 20. At each seed the preview and regular renderer shared one immutable snapshot and matched pixel for pixel outside the maze floor. The three captures are in `artifacts/screenshots/procedural-wall-review/`.
- Coverage checks matched every interior wall midpoint, found disjoint ground regions and open corridor centers, and verified reuse of the cached atlas on later frames. Across all three opening boards at their lowest gem bob, the smallest visible pickup silhouette was 61.7%. Cached draw medians in the offscreen sample were 3.8 to 4.0 ms.
- All 77 tests passed. The separate existing interior regression passed with the preview flag enabled. Scoped Flake8 and Mypy passed. Repository-wide Flake8 still reports five existing diagnostics, and Mypy stops on duplicate prior capture modules in `artifacts/previous-dist/`.
- Local source checkpoint 547db8b contains the isolated builder and material extraction utility. The opt-in runtime wiring, review atlas, and captures remain in the workspace for visual approval.


## Paired capstone component review — 2026-12-30

The revised capstones use a common cut list across both rows, with variable short, medium, and long paired segments. Each half is independently modeled and rendered, with an inset physical footprint for the center and transverse mortar gaps. Plain junction centers carry the row alignment. The two recessed square engraving variants remain full-width corner stones. The three facade courses retain their staggered masonry.

- Verified the 124×74 Blender ground projection, individual physical seam clearances and all three stone length classes. Both corner engravings retain geometric relief. The renderer preserves the approved ground footprints, visual rise, and draw depths.
- The local opt-in atlas supplied every component requested in the sample on seeds 42, 137 and 31415. The worst opening pickup visibility was 61.7%, and the cached atlas and immutable gameplay snapshot were reused.
- Captured matched seed-42 gameplay in the native 1920×1080 Classic window. The 1× comparison is cropped without resampling. The complete-board capture used a separate review atlas, exercised 335 native component keys after a normal movement input, and matched the baseline pixel for pixel outside the maze. Both views are in `artifacts/screenshots/paired-capstone-review/`.
- All 78 tests passed. Five targeted interior and topology checks passed with the preview enabled. Scoped Flake8 and Mypy passed. Repository-wide checks retain five earlier Flake8 diagnostics and duplicate capture modules in `artifacts/previous-dist/`.
- Local source checkpoint 683e549 contains the offline baker and procedural builder. The live opt-in wiring stays local and the complete-board capture uses its own review atlas. The annotated screenshots were not available in the workspace, so verification used the written joint requirements and live game captures.


## Minimum capstone pitch review — 2026-12-30

Paired caps reserve at least 28 horizontal pixels or 17 projected row pixels between transverse joints. The capped intervals merge short remainders and share the same cuts across both rows. Full-board seed 42 used 30–52 px horizontally and 19–34 px north–south. The footprint and collision graph retain their existing registration. The offline bake thickens the capstone lip and adjusts bevel chips, contact shading, warm gray-brown tones, moss, and cyan emission.

- The native Windows Classic capture at 1920×1080 exercised 293 native components. At the same immutable gameplay snapshot, pixels outside the maze matched the baseline. The updated capture is in `artifacts/screenshots/minimum-capstone-review/full-level.png`.
- All 79 tests passed, including minimum spacing over both axes and shared capstone seams. Scoped Flake8 and Mypy passed. Repository-wide checks retain prior findings.
- Source checkpoint 6cd4467. Full-level art remains a separate review capture, and the existing playable opt-in uses the updated sample atlas. No annotated screenshot was available for direct comparison.


## sRGB material calibration — 2026-12-30

The offline pack grades rendered stone through neutral `#8C7778`, illuminated `#CBA67C`, and shadowed `#736470` sRGB reference points. Moss grades around `#5D5C12`. The grade retains luminance detail, mineral differences, alpha silhouettes and cyan emission. The minimum paired joint pitch is 34 px east–west and 20 projected px north–south, about 0.27 cell. The full seed-42 board uses pitches of 34–52 px and 21–31 px respectively.

The 1920×1080 [gameplay capture](../artifacts/screenshots/stone-color-review/full-level.png) used 306 individual baked components. The exterior matched the baseline at the same gameplay state. Runtime caching, the renderer footprint and the 124×74 view are unchanged. The installed sample atlas stays opt-in and the full-board page is for review.


## Neutral stone and longer paired capstones — 2026-12-30

Removed the global color-anchor ramp. The offline pack selectively reduces yellow chroma in the baked stone while retaining luminance variation, relief, and the existing moss and cyan details. The reference comparison uses the original `pac1.png` crop. A separate annotated screenshot was unavailable.

Capstone pairs target 68 horizontal or 41 projected row pixels. The seed-42 whole board measured medians of 65 and 38.5 pixels, both about 0.52 world cells. Both rows share every transverse cut. Short ends merge into their neighbors. Longer stones are meshed and baked at their assigned dimensions. The 124×74 camera and ground footprint carry over.

- The native Classic Level 1 review used 298 baked component keys at 1920×1080 after movement. The same-snapshot comparison matched outside the maze floor. See `artifacts/screenshots/neutral-long-review/`.
- All 79 tests passed. Scoped Flake8 and Mypy passed. Repository-wide checks retain existing findings.
- Local checkpoint 66a3610. The full-board atlas is for review. The playable sample stays opt-in.


## Through-running coping and stone relief — 2026-12-30

The native Blender PNG, prepared atlas, and prior Pygame frame were compared at the location of one stone. Atlas packing preserved the alpha silhouette and the sampled 10th/90th-percentile luminance of 47/141. In the previous game frame the median and upper percentile fell from 131/141 to 127/137. The main lack of modeled relief was already present in the native bake.

Capstone courses now pass through the aligned arms of a tee or crossing without posing a new module seam there. True turns use a full-size turning stone with a recessed return joint or a square engraving. The face bodies still use the original disjoint footprints. Retained minimum pitches of 44/27 px were checked on seeds 42, 137, and 31415. Seed 42 had 47/30 px minimum pitches and 65/39 px medians through the continuous arms.

- The stones were rebaked with a deeper chipped lip, grazing edge light, baked contact relief, and a localized fascia shadow. The neutral color pack was retained. The updated native gameplay capture and the three-stage diagnostic are in `artifacts/screenshots/masonry-quality-review/`. The full board used 308 native component keys and matched the previous renderer outside the maze at the same gameplay state.
- All 80 tests passed. Seven targeted tests passed with the preview active. Scoped Flake8 and Mypy passed. Existing repository-wide findings remain.
- Local source checkpoint 97352c6. The full board is a review capture and the local playable sample stays opt-in. The red-arrow image was unavailable, so spacing was verified against the connected maze geometry.

### Straight-wall art studies — 79c3223
Blender 5.3.1 rendered three isolated scenes at 412×138 and 2060×690. Review panels and the editable project are local in experiments/source_assets/lvl1/desired output blocks/Wall study results. Source sheets 2, 3, 5 and 6 are comparison inputs only. No runtime or graphics API changes. Scoped Flake8 and Mypy passed and the suite passed 80 tests. Existing repository-wide lint and duplicate-module findings remain. The engraved cross and fracture contrast remain lighter than the supplied sheets. Await visual selection before integration.

### Moss-grown ashlar corner review — f13b9aa
Isolated Blender review only. Straight uses the established six paired allocations. Corner and annotated two-end mockup reserve full-depth square sockets with centered support joints and adjust adjoining cuts locally. The editable scenes and transparent 1x/5x studies are in experiments/source_assets/lvl1/desired output blocks/Ashlar revision/Review. Source annotation, sheet 6 and pac1 serve as comparison references only. No runtime, graphics API or production changes. Awaiting visual approval.
All 80 tests passed. Scoped Flake8 and Mypy passed. The local Makefile launchers point to a missing /usr/bin Python. Equivalent module runs reported five existing lint findings and duplicate capture modules under dist.

### Sunveil · original HD Classic wall review

Created the isolated experiments/sunveil preview with an original atlas and shared half-cell wall graph from the assigned mazegenerator 2.1.0 adapter. The former HD path kept cropped legacy attachments outside the field and alternate previews could fall back to other artwork. Sunveil registers only its own profiles, with no legacy fragments or seed-specific layouts. No purple-arrow attachment was available to identify particular coordinates.

Validated 201 generated layouts, all 15 non-empty connection masks, all four exterior attachments, shared edge alpha and non-overlapping projected rectangles. Captured 1920×1080 Classic gameplay for 42, 137 and 31415 in artifacts/screenshots/sunveil. Verified unchanged game snapshots during capture and compared the cached exterior pixel for pixel with the original HD plate. All 80 existing tests passed. Scoped Flake8 and strict Mypy passed. The root launchers point to missing /usr/bin Python. Module equivalents found five pre-existing style errors and duplicate bake modules in dist. No commit or production switch pending visual approval.

### Sunveil full-bleed environment review

Reframed only the kit architecture, replaced the stairs and coping with a level continuation of the HD floor between torch pillars, varied adjacent stone and foliage choices and adjusted contact falloff. The extra floor has no gameplay cells. Threshold.cmd opts in and Play.cmd restores approved Sunveil. Captured seed 42 before and after on one live Classic snapshot. The before PNG matches the prior Sunveil capture byte for byte. Projection, scene positions, profile rows and bounds matched. No separate new annotated entrance image was available, so the written entrance brief guided placement.

80 tests passed, 201 layout checks passed and Sunveil Flake8 and strict Mypy passed. Repository module checks still report five unrelated Flake8 findings and duplicate bake modules in dist. No production switch or commit pending visual approval.

### Sunveil environmental polish review

Sunlight.cmd adds stone jamb returns, flush bronze inlay, local torch and water light, moving cascade highlights and basin rings, and tighter foot and masonry shadows. Existing gem animation remains active. The approved Threshold capture matches the comparison baseline byte for byte. Unchanged profile placement, camera and live snapshot checks passed. Decoded all 240 frames of the 1920×1080 seed 42 gameplay preview at 30 fps. All 80 tests passed. Sunveil Flake8 and strict Mypy passed. Repository checks retain the five unrelated Flake8 findings and duplicate dist bake module. No production changes or commit pending final visual approval.

### Southern panorama visual review

Built a single painted facade, gate piers, torch brackets and level paved passage in south-final.png. The opt-in Passage.cmd loads a pre-registered background and bypasses the old entrance, inlay and reveal layers. Sunlight.cmd retains the previous treatment. Reviewed seeds 42 and 137 at 1920×1080. All pixels outside the 1364×184 southern region matched the prior renderer on the same snapshots. Seed 42 baseline matched the prior file hash. Decoded 240 video frames at 30 fps. All 80 tests and Sunveil Flake8 and strict Mypy passed. Existing unrelated root lint findings and duplicate dist bake modules remain. No commit or production replacement pending approval.

### Moss Court temple redesign

Classic Level 1 uses TempleCourt at 1920×1080 with the existing 11×7 projection. The supplied empty back.png provides continuous paving and the fenced passage. The Sunveil page supplies the stone shapes, foliage and corner jewels. Rebuild offline with python -m experiments.sunveil.bake_temple. Other sizes retain their existing fallback. No engine, seed or collision edits.

Captured artifacts/screenshots/temple-classic-1.png from live seed 42 after 90 updates. Confirmed unchanged snapshot, 94 projected wall placements, central alpha coverage for all 15 connection masks on 42 variants and player/brute foot anchors. Scoped Flake8 and strict Mypy checks passed. Limited validation to this scene and affected code per request. Uncommitted for visual review.

### Sunveil wall material review

Rebaked only temple-stone.png with bake_stone() for warmer weathered caps, worn bevels and recessed faces. Atlas alpha matched exactly. Same-state seed 42 capture artifacts/screenshots/temple-aged-stone.png changed zero pixels outside the wall masks. Scoped Flake8 and strict Mypy passed. No runtime changes or commit pending review.

### Approved Sunveil temple · Classic Level 1

Approved the 1920×1080 frame artifacts/screenshots/sunveil-target.png. TempleCourt uses the live Sunveil graph and full-bleed back.png environment. The wall-only stone-samples.png contains cap, bevel, face and jewel samples from the supplied 1672×941 target (05dd4c3f). Rebuild the approved atlas with experiments.sunveil.bake_temple.bake_stone(). The final review used a live seed 42 gameplay capture after 90 updates. No additional tests requested.

### Moss Court lightweight polish preview

TempleCourt now uses projection-scaled soft torch glows, fading foot contacts for all six hop positions, sparse dust and staggered facet glints. Basin light is stationary. No changes to wall or background bitmaps, maze or gameplay. Captured artifacts/screenshots/sunveil-polish.mp4 at 1920×1080, 30 fps for 10 seconds on Classic Level 1. Play remained active at 860 points. Reviewed a full-resolution frame and ran scoped Flake8. Other resolutions were not captured. Pending visual review.

### TempleCourt cascade review

Approved static polish checkpoint 1985ac5 on codex/moss-court-sunveil. Reused LitCourt's masked 16-frame sheet and four additive blits with independent timing on the active HD court. Re-registered impact points and expanded the lower-left coverage. Background and walls unchanged. Captured artifacts/screenshots/sunveil-water.mp4, eight seconds at 1920×1080 and 30 fps. Scoped Flake8 passed. Water preview pending approval.

### Classic campaign themes

Classic uses one elevated renderer across five world pairs. Level 1 retains its approved reference frame pixel for pixel at 1920×1080. Other viewport sizes fit the complete composition and draw the HUD at native size. Existing modular artwork fills the remaining slots and supports custom maze dimensions. No new level art. Ten focused application and viewport tests passed. Scoped checks passed.
Verified 80 combinations across all ten stages, two initial seeds and four viewport sizes. Exercised fullscreen entry and exit using SDL dummy video and verified a custom 27×19 board at 960×600. A clean checkpoint checkout matched the approved 1920×1080 capture pixel for pixel. Repository-wide Flake8 retains five existing findings and Mypy stops on duplicate dist bake modules.

## Repository layout

Moved maintained game modules under `src/`, prepared resources under `assets/`, and development material into `tools/`, `experiments/`, and `artifacts/`. Promoted the live Sunveil dependencies into `src/app/sunveil/`. The root CLI and packaging command remain available. The [repository map](repository_layout.md) lists the modules to review for peer evaluation.

- 80 tests passed. Both mandatory Flake8 and Mypy commands passed. Two existing F5 tests now select the responsive Moss Court renderer they exercise.
- Matched before-and-after menu, 1920×1080 Classic Level 1 and 1100×740 Adventure Level 1 frames were pixel-identical. Installed the Windows ZIP dependencies offline in a clean environment and drew both modes through the required launcher. The Python wheel also built successfully.
- Existing visual approval gates remain in place.

### Classic Level 2 · Moonlit Sanctum

Added only the second theme slot and two assets for visual review. ImageGen cleared the supplied Moonlit Sanctum concept to make the empty temple plate. The offline bake mapped the 1672×853 interior below the 59 px header to moonlit.png at 1824×929. Moonlit-stone.png uses the approved court-final-stone.png profiles with cool stone colors and the supplied crescent jewel. No new runtime graphics operations.

Captured artifacts/screenshots/moonlit-sanctum.png at 1920×1080 after advancing Classic through Engine.next_level with the assigned generator and running 95 updates. Compared both scenes in the same process. Pitch 130×84, origin (197, 190), scene bounds, actor frames, sprite pitch and 19×30 gem registration matched. Wall atlas alpha matched byte for byte and drawing preserved snapshots. No seed, gameplay or Level 1 changes.

Flake8 and standard Makefile Mypy passed. Optional strict Mypy reported 11 existing errors in tools and tests (missing imports, re-exports and type narrowing). Limited gameplay checks to the live transition and capture. Uncommitted pending visual approval.

### Classic 1–2 overlay review

The shared renderer now extends the outer scene colors into unused margins, keeps the original board fit, and draws a fading HUD with heart and gem icons. Controls appear on pause. tools/bake_inlays.py generates the icons and supersampled jade and crescent artwork. Original scene and wall PNGs remain intact.

Pacman.pdf pp. 13–14 requires both ghosts and Super-pacgums in the corners. A small same-cell marker replaces the covered power gem while an enemy is close. No changes to the engine. Both 11×7 starts verified 72 ordinary gems excluding all initial actor cells and four corner powers. Application captures under artifacts/hud/classic-{1,2}-{0,95}.png verified unchanged snapshots and 130×84 pitch at (197,190) in scene coordinates at 1920×1080. Level 2 used a seeded test RNG for the comparison. Flake8 and standard Mypy passed. 16 Classic app and engine tests passed. Pending visual approval, uncommitted.

### Minimal Classic HUD review

Classic now uses hearts, a centered timer, gem and score icons, active-only power time and a small cheat key indicator. Subject §6.8 requires a visible current level, so LV stays beside the hearts. Pause shows mode, number and title. Levels 1 and 2 extend the scene with sampled stone courses and aligned caps. No engine or generator changes.

Three focused cheat indicator cases passed. Flake8 and standard Mypy passed. Actual 1920×1080 captures under artifacts/hud/minimal-*.png include both levels, pause and active power. The matched gameplay images were pixel-identical from y=116 through 1045, below the previous gradient and above the former bottom extension. Uncommitted for visual approval.

### Classic power and cheat indicators

The active sword meter uses the configured power duration. The bottom shortcut strip displays the saved activation key and all ten existing commands. Persistent effects stay gold and one-shot commands flash. No engine or binding changes. Seven cheat tests passed including three viewport sizes. Flake8 and standard Mypy passed. Captured artifacts/hud/indicators.png at 1920×1080 with invincibility, frozen enemies and Super Gum active. Pending visual approval, uncommitted.

### Classic indicator art review

Ten evenly spaced slots with inset numbers and names below replace the strip. Only active toggles have gold frames. The rounded sword meter has no backing panel. A matched 1920×1080 capture (artifacts/hud/hotbar.png) differed only in the two indicator regions. All seven cheat tests, Flake8 and standard Mypy passed. No control or gameplay changes. Pending approval, uncommitted.

### Floating Classic HUD review

The 920×72 translucent panel sits 20 px above the bottom edge. Its ten borderless icons use 80 px spacing. Gold underlines mark active effects. Power uses a 112×14 track and 17 px ivory text. The matched 1920×1080 capture in artifacts/hud/floating-panel.png differed from hotbar.png only in the indicator regions. Seven cheat tests passed, including alignment and underline checks at three resolutions. Flake8 and standard Mypy passed. No gameplay or key changes. Uncommitted pending approval.

### Approved Classic HUD checkpoint

The shared HUD keeps the approved layout, palette and 920×72 panel. Its digits use the Arial fallback with equal advances at 14, 17, 21 and 27 px. Shortcut numbers now use 17 px. The offline tools rasterize icons at high resolution and filter them to their existing footprints. The panel is drawn only when Cheat Mode is enabled.

15 focused application and cheat tests passed, including pixel restoration after disabling the panel, tabular advances and shortcut alignment at three viewport sizes. Flake8 and standard Mypy passed. The 1920×1080 matched gameplay region between the HUD and panel was pixel-identical. Verified both Classic scene manifests' referenced PNGs. This checkpoint includes the approved shared scene and HUD work above.

### Classic cheat feedback

Transient messages now share one two-second toast with a 450 ms fade. The level picker keeps its existing position. The toast sits above the panel on Moss Court at 960×600, 1360×768 and 1920×1080. When fewer than 22 pixels remain above the panel, the toast uses the spare bottom margin. Nine cheat tests, Flake8 and standard Mypy passed. Activation and deactivation captures are under artifacts/hud/toast-*.png.

### Classic level selector

Key 9 now shows a numbered grid by Levels, ordered left to right with the selection in gold. The original controls and confirmation toast remain. Verified two rows at 1920×1080 and 1360×768, and one row at 960×600. With insufficient clearance above the panel the compact row uses the bottom margin. Two focused tests, Flake8 and standard Mypy passed. Capture in artifacts/hud/level-grid.png.

### Right-side level picker preview

Classic now orders the shortcut row from 0 Reset through 9 Levels. Opening Levels extends the panel to the right with a two-row number grid. Verified at 960×600, 1360×768 and 1920×1080. All 12 cheat tests, Flake8 and standard Mypy passed. No input changes. Capture in artifacts/hud/levels-right.png. Awaiting visual approval.

### Direct level selection

With Cheat Mode enabled, 9 now waits for one fresh digit while play and movement continue. The inline prompt explains that 0 loads level 10. Esc cancels. Outside selection 0 still resets cheat effects. The direct shortcut covers the first ten levels. Longer custom campaigns can still advance beyond ten through progression or Skip. Verified all ten digits, repeat suppression, number row and keypad, cancellation and a live jump to level 10. All 13 cheat tests passed. Captures in artifacts/hud/direct-level.png and loaded-10.png.

### Persistent level selection and loading

Press 9 once, then jump repeatedly with 1–9 or 0 for 10. Esc exits selection without pausing. Disabling Cheat Mode also exits. Verified 9 → 2 → 3 → 6 → Esc → 6 (Super Gum). The renderer reuses bounded caches for atlases, scenery and lighting, retains the fitted woodland background and blends RGB columns in bulk with the original rounding.

At 1920×1080 with SDL dummy, a fixed test RNG and direct input through first draw, first visits to levels 2/3/6 measured 477/2898/2839 ms before and 150/385/211 ms after. Repeat visits measured 68/60/57 ms. Single local sequence, excluding display flip. Ground RGB checksums matched across six transitions. 29 focused tests passed, plus Flake8 and standard Mypy.

### Classic cheat panel idle motion

Five seconds after enabling cheats or the latest numeric press, the panel slides down over 320 ms and leaves 38 px visible. The next number acts immediately and raises it over 200 ms. Movement does not reset the idle timer. Level selection remains active. Verified rendered open, idle, keypad wake and idle selection frames. All 14 cheat tests, Flake8 and standard Mypy passed. Preview remains uncommitted.

### Engraved wall rune preview

Classic 1 uses six amber engravings in reference order on existing HD caps. Classic 2 restores the original framed moon. Matched 1920x1080 gameplay captures in artifacts/hud/{diamonds,carved}-{1,2}.png showed zero differences outside the six Classic 1 sockets and zero differences anywhere in Classic 2. Drawing preserved both snapshots. Seven Classic app tests, Flake8 and standard Mypy passed. Pending visual approval.

## Classic Level 3 — Whisperwood visual review

Registered the 13×8 forest scene at (197, 190) with 110×74 cells and sprite pitch 124. The installed mazegenerator 2.1.0 supplied two different live layouts through the existing MazeGenerator(perfect=False) adapter. The first capture exposed excessive and clipped carvings. Limited them to five complete straight caps and retained the eye diamonds on turns. The final 1920×1080 application capture after 95 updates is artifacts/screenshots/whisperwood.png. Drawing preserved the engine snapshot. Flake8 and mandatory Mypy passed (65 files), as did all seven Classic app tests. No changes to the first two theme entries or their assets. Awaiting visual approval before a local commit.

### Whisperwood eye refinement

The new 1706×922 transparent ImageGen source in experiments/visual_target/whisperwood/emerald-eye.png was downsampled offline into the existing diamond centers. Comparing the previous atlas found changes confined to the 54 eye regions. Matched 1920×1080 gameplay captures (artifacts/screenshots/eye-before.png and whisperwood-eye.png) with test RNG seed 302 differed only at seven eye locations. No runtime code changes. Awaiting approval.

### Whisperwood plain stone

Removed the entire green diamond, including its gold frame and leaves. Restored plain adjacent stone in all 54 atlas slots. The other five forest engravings remain. Matched 1920×1080 gameplay capture in artifacts/screenshots/whisperwood-plain.png.

## Classic Level 4 — Duskwood Hollow

Captured artifacts/screenshots/duskwood-hollow.png at 1920×1080 after transitioning from the rendered third stage and running 95 updates on a random 13×8 maze. The application displayed LV 04 and 40 points. Drawing preserved the engine snapshot. Only campaign slot 4 changed in this step. Its scene settings match Level 3 except for the two art paths. The Whisperwood asset hashes stayed unchanged. Atlas differences were confined to the 54 diamond regions. Reused the audited image-buffer operations without additional runtime graphics calls. Flake8, mandatory Mypy (65 files) and seven Classic app tests passed. Uncommitted pending visual approval.

Level 4 revision — Removed the four-leaf wall diamonds by sharing the plain Whisperwood stone atlas. The five engravings and Duskwood scenery remain. Captured artifacts/screenshots/duskwood-plain.png at 1920×1080.

## Classic 5 and 6 — Crystalfall Cavern and Emberdeep Mine

Used the existing assigned generator with test RNG seed 563 for repeatable captures. Native Windows Pygame CE 2.5.9 displayed both stages fullscreen at 1920×1080 and windowed at the minimum 960×600 via F11. Verified the configured 13×8 and 15×9 grids, four corner powers, immutable snapshots across presentation changes, unchanged campaign entries outside 5 and 6 and all wall rectangles within (197,190,1430,592). Initial mine walls partly covered gems. Corrected the atlas face depth and cap registration and inspected the new captures. The 87-update gameplay frames are artifacts/screenshots/crystalfall.png and artifacts/screenshots/emberdeep.png. Flake8 passed, mandatory Mypy passed on 65 files and 49 tests passed across Classic app, engine, cheats and assigned maze. No commit pending visual approval.

## Classic 7 and 8 — Sunspire Temple and Falcon Dunes

Used the two 15×9 campaign slots and verified the rest of the manifest was unchanged. Registered separate plates and wall atlases. Revised the wave design after inspection to span two horizontal stones. Native Windows Pygame CE captures after 87 updates per stage are artifacts/screenshots/sunspire.png and artifacts/screenshots/falcon.png. The capture harness used test RNG seed 783 with the assigned generator. Verified 1920×1080 fullscreen, 960×600 minimum, F11 round trips without snapshot changes, four corner powers and wall rectangles within (197,190,1430,592). Flake8 and mandatory Mypy passed on the final code (65 files checked by Mypy). All 49 selected Classic app, engine, cheat and assigned maze tests passed. No commit pending visual approval.

## Classic 9 and 10 — Ravenhold Keep and Crownfall Throne

Native Windows Pygame CE captures after 87 updates per stage are artifacts/screenshots/ravenhold.png and artifacts/screenshots/crownfall.png (test RNG seed 910). Initial random cap assignment omitted the wall crowns. Selecting full turns near four compass points gave four emblems per stage for seeds 910, 122, 235 and 749. Adjusted the throne scenery to clear the timer. Verified native fullscreen 1920×1080, 960×600 minimum, F11 snapshot preservation, 17×10 grids, all four corner powers, wall bounds and unchanged manifest entries 1–8. Flake8 passed, Mypy passed on 65 files and all 49 selected Classic app, engine, cheat and assigned maze tests passed. Awaiting visual approval before committing.

## Classic ornament review — all ten stages

Captured old and new native Windows Pygame CE gameplay, using test RNG seed 7391 and 65 updates per stage. The local gallery is artifacts/ornaments/index.html. The comparison sheets use 3× nearest-neighbor gameplay crops. All 40 frames had the requested 1920×1080 or 960×600 dimensions. Matched wall coordinates, profiles and clip sizes across captures. Verified F11 round trips, frozen snapshots, corner powers and cap containment. A first-pass fringe on the engraving lip was corrected before recapture.

Each stage had 5, 5, 7, 7, 7, 9, 9, 9, 13 or 13 of each ornament type respectively. Across all ten scenes, 168 decorated tiles stayed within the opaque top surface for the reviewed seed. Level 7 fits the 401×402 sun to 22×22 before the contact shadow. At minimum size the smallest emblems occupy about ten pixels of height, limiting fine detail. Flake8 passed, Mypy passed on 67 files and 54 targeted tests passed, including pixel containment, density, cache reuse and modular fallback. Uncommitted pending visual review.

### Enemy perception preview

Shared simulation uses seeded patrol, directional wall-tested sight, 10% chase acceleration and up to two seconds of last-seen cell search. Super Gum and corner respawns take priority. Classic 1 keeps green slime and red brute, adding fire slime and obsidian guard. Classic 2 uses Nightwing, Frostwing, Bone Sentinel and Hex Wraith. New concept-derived poses have two frames per facing with mirrored left views. Classic 3–10 retain their existing visuals.

92 pytest tests passed. Makefile Flake8 and Mypy commands passed. Manual checks covered Tab gating, key repeat, score exclusion and frozen memory expiry. Captured artifacts/enemy-{1,2}.png at 1920×1080 and enemy-ai.mp4 at 1280×720, 24 fps for 14 seconds. Existing generator warns that 11×7 cannot fit its 42 motif. Visual approval pending, no commit.

### Vision UI review

Replaced sparse floor samples with translucent, wall-clipped teal and amber polygons. TAB controls Vision in Classic Cheat Mode and uses the shared toast and toolbar. Checked Pacman.pdf sections 6.1, 6.3 and 6.5. No changes to movement, frightened rules or corner returns. 94 tests passed including sight, rendered colors, wall clipping, Tab repeat and F3 exit. Flake8 and standard Mypy passed. Checked 960×600, 1360×768 and 1920×1080 and native Windows F11 round trip. Captured artifacts/vision-{patrol,pursuit,moon}.png and vision-demo.mp4 (336 frames, 14 s). Pending visual approval, uncommitted.

### Classic 1–2 enemy personalities

Implemented eight profiles and a shared observation, forecast and route pipeline. Only the first two Classic difficulty records are active. See [tuning and paired simulation results](enemy_ai.md). All 101 tests passed, Flake8 and standard Mypy passed. The two 12-second 24 fps previews under artifacts/personality-{1,2}.mp4 use scripted legal turns, invincibility and Tab vision. Initial fixed maze and seeded second generation use the existing wheel. Screenshots are 1920×1080. Human balance review and approval pending. No commit.

### Navigation review

Classic 1–2 use bounded departure memory, cycle detection and fresh corridor selection. See docs/enemy_ai.md. On 16 paired 60-second Classic 2 runs (level RNG seeds 99–114, walk seeds 28–43, invincibility), mean warrior arrivals revisiting a cell in the prior 12 steps fell from 35 to 16.25. Mean distinct cells rose from 59.13 to 60.56. Repeated suffixes of length 2–12 across all states fell from 64 to 1. These counts include legitimate retracing. No change to sight, profiles, difficulty or drawing.

110 tests passed, including six generated seeds, loop exits, search exhaustion, dead ends, hidden movement and tactical priority. Flake8 and standard Mypy passed. Decoded samples from artifacts/skeleton-navigation-60s.mp4 (1280×720, 1440 frames at 24 fps). The preview uses seeded legal turns, Vision and invincibility. Pending approval. No commit.
