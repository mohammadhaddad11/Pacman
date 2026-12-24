# Development status

Updated 2026-12-24. **M1–M3 are complete. The Moss Court foundation is approved. The playable Classic pilot awaits review.**

## Playable Classic pilot — awaiting review

Classic stage one renders the approved Moss Court art over the assigned generator's actual wall edges. The normal configuration produced 15 × 11 cells, four enemies, four relics and 142 ordinary gems. The stowed-sword sheet serves normal play and the drawn-sword sheet follows the engine's power timer. The other stages and Adventure continue through their existing renderer.

A scripted keyboard run in the normal fixed-step application loop cleared the level without cheats and entered stage two with 1,620 points and two lives. The [full frame](screenshots/moss-classic/classic-level-1.png) and [12.6-second recording](screenshots/moss-classic/classic-level-1.mp4) are 1100 × 740. The recording was decoded and checked at 378 frames, 30 fps. Pytest passed all 56 tests. Mypy passed on 38 files. Repository Flake8 reports the prior E501 in scripts/bake_geometry.py line 26. Broader rollout awaits user review.

## Isolated visual target — earlier approval evidence

Moss Court is a standalone 7 × 7 Pygame CE study. The [source audit and instructions](prototypes/visual_target/ASSET_AUDIT.md), [full-resolution frame](prototypes/visual_target/moss-court.png) and [5.5-second recording](prototypes/visual_target/occlusion.mp4) are ready for review. The central wall hides the legs on the rear pass. The character draws over its face on the return pass.

The full suite passed 56 tests. The mandatory Mypy command passed on 33 files. Prototype Flake8 passed. Repository Flake8 has one pre-existing E501 in scripts/bake_geometry.py line 26. Visual approval is the next decision before integration or resuming M4.

## M3 verified evidence

| Check | Actual result |
| --- | --- |
| Settings and launch | Tested one-argument enforcement, missing and malformed files, invalid encoding and nested malformed input, comments, inheritance, unknown keys and safe defaults. |
| Shared Classic rules | Tested buffered turns and interpolated motion, wall blocking, single-hit life loss and center respawn, collectible scoring and ordering, timed power, ghost pursuit/retreat and reappearance, pause and timeout, and the six review commands. Fixed frightened ghosts taking a worse path because the previous cell was excluded. |
| Ten-stage progression | A scripted player cleared every ordinary gem on all ten assigned-package boards through regular movement and collected a victory with retained lives and score. Invincibility and enemy freeze were enabled for this deterministic review run. |
| Screen and score flow | Verified both result screens, name editing, persistent ranked scores, top ten and tie order, corrupted file recovery, and safe write failure. Verified launch and rendering with Adventure imports blocked. |
| Native Windows SDL | All seven screen/event-loop tests passed. Captured menu, instructions, Classic, pause, loss, victory and highscores in `dist/classic-m3/`. Inspected the pause, result and score screens. |
| Lint and tests | Required Flake8 and Mypy commands passed. Mypy checked 25 first-party source files. Full pytest run passed 53 tests. |

The [asset backlog](docs/missing_assets.md) now includes per-object directions, states, frame counts, dimensions, style, filenames, priority and existing fallbacks. Smooth movement already follows the simulation. The manifest-driven clip resolver and fallback playback are designed for M4.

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
- Earlier Windows movement, collection and pause smoke checks exercised both modes against the sibling `mazegen` 0.1.0 package. Earlier stage screenshots in `screenshots/` come from that run and programmatic stage advancement. M2 produced a separate Classic screenshot at `dist/classic-m2.png` against the assigned dependency.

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

The two new test sheets are applied in the isolated prototype. Both versions are playable. See the [matched comparison](prototypes/visual_target/comparison.png) and [updated asset audit](prototypes/visual_target/ASSET_AUDIT.md). Eight turns use the four supplied elbow orientations. The original frame matched the saved checkpoint pixel for pixel. Geometry, alpha and pose-anchor checks passed. The full suite passed 56 tests, Mypy passed on 35 files and prototype Flake8 passed. Repository Flake8 still reports the pre-existing line-length error at scripts/bake_geometry.py:26. M4 remains paused for visual approval.

## Moss Court floor and foliage review

The isolated prototype now renders supplied flagstones and foliage with the approved-for-testing wall and brute kit. See the [updated scene](prototypes/visual_target/scenery/moss-court.png) and [separate player camera study](prototypes/visual_target/scenery/player-study.png). Four master tiles passed all pairwise seam checks on both axes at master and display resolution. All 16 vegetation anchors are on blocked ground. Wall continuity passed, and both previous prototype frames still reproduce exactly. The suite passed 56 tests; Mypy passed on 36 files and prototype Flake8 passed. Repository Flake8 retains the prior E501 at scripts/bake_geometry.py:26. M4 remains paused for visual approval.
