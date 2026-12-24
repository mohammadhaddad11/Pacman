# Current architecture

```mermaid
flowchart LR
    CLI["pac-man.py"] --> Config["core.config"]
    CLI --> App["app.Application"]
    App --> Scores["app.Scores"]
    App --> Engine["core.Engine"]
    App --> Screens["app.Screens"]
    Engine --> Source["MazeSource"]
    Source --> External["ExternalMaze → installed mazegen"]
    Source --> Fixture["FixtureMaze → static board"]
    Engine --> Encounters["Encounter protocol"]
    Adventure["DungeonEncounter"] -. implements .-> Encounters
    Engine --> Snapshot
    Snapshot --> Screens
    Screens --> Classic["ClassicRenderer"]
    Screens --> Dungeon["DungeonRenderer"]
```

| Boundary | Responsibility |
| --- | --- |
| `pac-man.py`, `core/config.py` | Check argument count, load and normalize settings, report recoverable startup problems. |
| `app/application.py`, `app/screens.py`, `app/highscores.py` | Poll input, switch screens, choose the maze provider and renderer, and load or atomically replace the JSON score table. Adventure imports are inside the Adventure startup path. |
| `core/maze.py`, `core/maze_adapter.py` | `MazeSource.make(Level, seed)` returns an immutable maze with synchronized masks, usable cells, unique wall edges and graph queries. The current external adapter uses the sibling distribution and the fixture serves one static board. See [progress](../PROGRESS.md) for the alternate distribution. |
| `core/engine.py` | Accepts direction, pause and cheat commands. Owns positions, clocks, damage, collectibles, scoring and stage transitions. Caches shortest distances from the current player cell. |
| `Encounter` and `adventure/encounters.py` | Optional coordinate-only policy returns `Attack` and `Mark` values. The engine resolves actual movement, damage and cancellation. Classic injects an empty policy list. |
| `Snapshot` and `app/board.py` | Frozen scene and pose types cross the simulation boundary. The renderer protocol supplies a stage label and consumes a snapshot to paint a surface. |
| `classic/renderer.py`, `adventure/renderer.py`, `adventure/themes.py` | Classic caches a geometric board. Adventure caches the floor and atlas, then draws wall faces and actors in ground-depth order. Theme data selects textures, roster and traps. |

A frame polls input, measures elapsed time with `perf_counter`, runs up to the accumulated 120 Hz simulation ticks, snapshots, paints and presents. A simulation tick moves the player, applies collections or power, checks stage completion, advances enemies or attack plans, then resolves contact and hazards. Paused simulation leaves local clocks stopped.

Pygame CE is a desktop dependency. The imported maze distribution is external. Pillow is an offline asset-preparation dependency. Prepared PNGs and their manifests ship with the run-time code.
