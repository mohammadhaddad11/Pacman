# Development status

Updated 2026-12-24. **M1 complete at this checkpoint. M2 is queued and requires approval.**

## Verified evidence

| Check | Actual result |
| --- | --- |
| Assignment and artwork inventory | Read Pacman.pdf v1.0.0 and inspected the 11 supplied source images. |
| Maze tests against the sibling checkout | Built and installed `mazegen` 0.1.0 from `D:/amazing`, commit `5454f3c`. Generated and validated 25 seeds each for 9×7, 9×8, 10×7, 15×11 and 27×19. All 125 passed under this package. |
| Native Windows graphical smoke | `scripts/capture.py` exercised movement, collection and pause in both modes using SDL's Windows driver and `mazegen` 0.1.0. Each mode reached 40 points. The latest capture measured 1.77 ms median Classic and 2.43 ms Adventure for draw plus flip on this host. |
| Screenshot coverage | Initial menu, Classic and Adventure frames were inspected. A second capture followed typography and board changes. It produced menu, Classic, pause and all ten Adventure views under `screenshots/`. The ten-stage set was captured by programmatic advance, with full playthrough and final visual review still pending. |
| Required Flake8 invocation | Failed. First-party diagnostics in `package.py` and `scripts/capture.py`, plus one in the unpacked external package directory. |
| Required Mypy invocation | Failed across the workspace because the unpacked external package includes an untyped function. The same flags passed on 21 first-party source files. |
| Pytest | Exit 5. No tests were collected. Scripted smoke and seed checks above were exercised separately. |

## Implemented baseline

- Commented config, external and fixture maze adapters, shared game engine, Classic renderer, app screens, persistent top-ten handler and cheat mappings.
- Adventure viewport, prepared atlases, ten theme records, four special enemy attack plans and optional periodic floor/dart traps. Their full acceptance scenarios remain pending.
- Makefile and a local ZIP packaging script are present. Release build, clean install and launch are pending.

## Known defects and blockers

- The project now contains `Pacman.whl/`, an unpacked `mazegenerator` 2.1.0 distribution. Its constructor takes `size`, `perfect`, `entry_cell`, `exit_cell`, and `seed`, populating `.maze`. Current code imports `mazegen` and expects the different sibling API. The supplied directory has been inspected, and its identity as the assigned package and game integration remain open.
- The source shows that `mazegenerator` treats seed zero as random and conditionally stamps a centered blocked pattern. M2 must verify deterministic first-level settings and the center/corner spawn contract across defense configurations.
- Graphics source audit begun against official MLX CLXV 2.5. Atlas clipping, copy/alpha behavior, campus version and Fedora Wayland still need verification.
- First-party lint failures and the missing automated suite remain open. Fedora/GNOME play, complete campaign and score flows, packaging and all attack/trap acceptance are outstanding.
- Artwork redistribution rights, team logins and publication authorization are outstanding.

## Next milestone

**M2 — Assigned maze integration and core prototype.** Confirm which package is assigned, install it without vendor changes, adapt its observed public interface, and pass the generation and Classic smoke criteria in [ROADMAP.md](ROADMAP.md).
