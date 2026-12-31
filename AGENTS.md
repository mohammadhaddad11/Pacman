# Relic Run development instructions

- Start with [PROJECT_SPEC.md](docs/PROJECT_SPEC.md), [ROADMAP.md](docs/ROADMAP.md), and [PROGRESS.md](docs/PROGRESS.md). Read only the code, tests, and assets relevant to the active milestone.
- The local Pacman.pdf is authoritative for mandatory requirements. The original brief adds scope where compatible. Verify names, behavior, API signatures, and assets against source or test evidence. Record uncertainty explicitly.
- Preserve the external A-Maze-ing package as supplied. Verify its identity and public API. The fixture is development-only and requires explicit selection.
- Use Python 3.10+, type hints, PEP 257, a virtual environment, and Pygame CE only. Keep the core free of Pygame and Adventure imports. Render immutable snapshots. Keep optional Adventure behavior configurable and contained.
- Compare every runtime graphical operation with the applicable MiniLibX interface before relying on it. Maintain [the graphics audit](docs/graphics_compatibility.md). Keep original art and provenance intact.
- Use the exact mandatory lint commands in the Makefile. Leave publication and external account changes pending explicit authorization.

## One milestone per approval

1. Read these instructions and the three project context documents, inspect relevant code, and identify the next incomplete milestone and its acceptance criteria. Begin it only after user approval.
2. Make focused changes, run relevant checks, and fix defects within that scope.
3. Validate acceptance, run lint, type checks and tests relevant to the milestone, and record actual results or blockers in PROGRESS.md. Update architecture, decisions and asset notes when they change.
4. Create a local Git checkpoint, report completed work, known limitations and the next milestone, then stop and wait for approval. Carry forward scope changes only after the user agrees and the specification reflects them.
