# Architectural decisions

| Decision | Rationale |
| --- | --- |
| One simulation and immutable snapshots | Keep game rules consistent while Classic and Adventure presentation evolve independently. |
| Row/column coordinates and reciprocal wall-bit topology | Validate the provider's data once and use the same traversable edges for movement, shortest paths and line-of-sight. Visual projection stays in the renderers. |
| External provider behind `MazeSource` | The course may reinstall the assigned package. Keep third-party code intact and adapt at the boundary. Use the handcrafted static board only when chosen explicitly. |
| Fixed simulation ticks and monotonic elapsed time | Keep movement and collisions consistent across rendering rates and make pausing a phase change. |
| Inject per-level Adventure policies | Keep abilities and traps removable. Policies propose effects in grid coordinates. Engine retains collision, scoring and damage authority. |
| Bake art, type and viewport-size variants offline | Avoid runtime font rendering and reduce the graphics API audit surface. Preserve original source art. M4 will choose optional clips and static fallbacks by manifest, with no effect on core movement. |
| Atomic JSON top ten with mode labels | Keep persistence inspectable and protect the existing file during writes. Review-assisted and fixture runs are excluded from ranking. |
| A checkpoint and approval between milestones | Make independent sessions resume from verified context and keep scope changes reviewable. |

## Assigned provider details

- Map configured seed zero to 2⁶³. The provider uses zero for automatic seeding, and 2⁶³ is outside the accepted configuration range. Preserve all positive configured seeds.
- Resolve the center among the one, two or four geometrically central cells. Prefer the original center when open. If the provider stamps a blocked cell there, select the next open central cell without rewriting its walls.
- Preserve the unpacked dependency locally and repack it for standard installation. Exclude the vendor directory from project lint while retaining the subject-defined lint commands.
