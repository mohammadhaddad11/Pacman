# Development status

Updated 2026-12-24. **M1 and M2 are complete. M3 awaits approval.**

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

- Classic screens, scoring, power, enemy behavior, campaign progression and highscores exist. Complete rule and screen acceptance is M3.
- Adventure viewport, prepared atlases, ten theme records, special enemy attack plans and optional periodic floor/dart traps exist. Their complete visual and gameplay acceptance is pending.
- The root packaging script now accepts the assigned wheel name. Release build, clean install and launch are pending M9.

## Remaining limitations

- Graphics comparison started against official MLX CLXV 2.5. Atlas clipping, copy and alpha behavior, campus MLX version and Fedora Wayland still need verification.
- Fedora/GNOME play, full campaign and score flows, package installation tests, and all Adventure attack/trap acceptance remain open.
- Team logins, artwork redistribution rights and publication authorization remain outstanding.

## Next milestone

**M3 — Complete Classic acceptance.** Exercise CLI/config errors, scoring and lives, collectible and enemy states, ten-stage progression, pause, end screens and persistent scores. Verify that Classic runs without Adventure imports.
