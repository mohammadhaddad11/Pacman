# Current architecture

```mermaid
flowchart LR
    CLI["pac-man.py"] --> Config["core.config"]
    CLI --> App["app.Application"]
    App --> Scores["app.Scores"]
    App --> KeyPrefs["app.cheat_keys"]
    App --> Engine["core.Engine"]
    App --> Screens["app.Screens"]
    Engine --> Source["MazeSource"]
    Source --> External["ExternalMaze → installed mazegenerator"]
    Source --> Fixture["FixtureMaze → static board"]
    Engine --> Encounters["Encounter protocol"]
    Adventure["DungeonEncounter"] -. implements .-> Encounters
    Engine --> Snapshot
    Snapshot --> Screens
    Screens --> Classic["TempleCourt / MossCourt"]
    Screens --> Dungeon["DungeonRenderer"]
```

| Boundary | Responsibility |
| --- | --- |
| `pac-man.py`, `src/core/config.py` | Check argument count, load and normalize settings, report recoverable startup problems. |
| `src/app/application.py`, `src/app/screens.py`, `src/app/highscores.py` | Poll input, switch screens, choose the maze provider and renderer, and load or atomically replace the JSON score table. Adventure imports are inside the Adventure startup path. |
| `src/app/cheat_keys.py` | Map number-row and keypad input to cheat commands, reserve existing controls, and load or save the activation key beside the score file. |
| `src/core/maze.py`, `src/core/maze_adapter.py` | `MazeSource.make(Level, seed)` returns an immutable maze with synchronized masks, usable cells, unique wall edges and graph queries. The external adapter uses the assigned `mazegenerator` package. The fixture serves one static board when chosen in configuration. |
| `src/core/engine.py` | Accepts direction, pause and cheat commands. Owns positions, clocks, damage, collectibles, scoring and stage transitions. Caches shortest distances from the current player cell. |
| `Encounter` and `src/adventure/encounters.py` | Optional coordinate-only policy returns `Attack` and `Mark` values. The engine resolves actual movement, damage and cancellation. Classic injects an empty policy list. |
| `Snapshot` and `src/app/board.py` | Frozen scene and pose types cross the simulation boundary. The renderer protocol supplies a stage label and consumes a snapshot to paint a surface. |
| `src/app/sunveil/temple.py`, `src/app/moss_court.py`, `src/app/dungeon.py` | Classic uses the Temple Court renderer and the shared Moss Court path for responsive layouts. Adventure uses DungeonRenderer. Both paint immutable snapshots using prepared assets. |

A frame polls input, measures elapsed time with `perf_counter`, runs up to the accumulated 120 Hz simulation ticks, snapshots, paints and presents. A simulation tick moves the player, applies collections or power, checks stage completion, advances enemies or attack plans, then resolves contact and hazards. Paused simulation leaves local clocks stopped.

Cheat Mode is scoped to the current engine. The application debounces physical key presses, pauses while the level selector is open, and displays feedback with the existing bitmap HUD. The engine applies effects and permanently marks a run as assisted after a cheat is used. The score submission path checks that flag.

Pygame CE is a desktop dependency. The imported maze distribution is external. Pillow is an offline asset-preparation dependency. Prepared PNGs and their manifests ship with the run-time code.

### Moss Court lighting

Classic Level 1 composes the woodland background, cached floor and wall lighting, and ground-sorted actors in `src/app/moss_court.py`. `src/app/moss_lighting.py` supplies bounded RGB light stamps and RGBA shadow stamps. The floor and wall cache is keyed by maze, viewport, projection geometry and static lighting values. Per-frame actor and collectible stamps use the existing paint order. F5 reloads visual values independently of the engine.

### Moss Court perimeter

The pilot classifies the perimeter edges already present in `Maze.edges` and leaves interior wall sockets in the existing painter. `src/app/moss_boundary.py` loads the theme manifest and selects direction-specific baked modules. Their footprint joins the original corner pillars at the projected vertices. The corrected backdrop supplies the distant forest and waterfalls, the exterior modules enter the normal world paint list, and the low southern coping stays below the final playable row. The north center receives one size-checked arch with the torch positions calculated from that sprite. Collision, pathfinding and visibility geometry still originate from the immutable maze.

### Enemy perception

The engine samples core.sight.visible at simulation ticks using interpolated positions and wall masks. Exact diagonal crossings require both routes around the corner to be open. Routing changes at cell centers using Maze.distances. Patrol has its own seeded random stream. Classic uses app.vision to trace the same core.sight.obstruction crossings at arc samples and both sides of grid corners. Cheat Mode + Tab shows the resulting floor polygon and marks the run assisted. config.json accepts enemy_fov (1–360 degrees, default 120) and enemy_range (1–27 cells, default 3). Restart to apply.

app.enemy_art maps Classic slots to assets/game/enemy-turns.png, generated from the supplied monster concept sheet. Left poses were mirrored offline. Cached frames inherit the existing actor scale and foot registration.

### Classic personality pass

[Enemy AI and tuning](enemy_ai.md) describes the two active rosters, shared state transitions and proposed difficulty curve. Per-enemy sight in ActorView now feeds the existing floor polygon. The original two-second memory applies to the baseline roster. Profiled search times vary.
