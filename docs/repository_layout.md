# Repository layout and peer evaluation

```text
src/
  core/             Simulation, configuration and maze adapter
  app/              Application, UI, renderers, themes and visual effects
    sunveil/        Active Classic temple renderer and supporting modules
  adventure/        Adventure encounter policies
assets/
  game/             Runtime sprite atlases, backgrounds and manifests
  sunveil/          Runtime Classic temple resources
tests/              Automated tests
tools/              Asset preparation, baking and capture utilities
experiments/        Archived prototypes and local source artwork
docs/               Architecture, planning and peer-review notes
artifacts/          Local captures, recordings and comparison outputs
build/              Local build intermediates
dist/               Distribution wheels and release archives
Pacman.whl/        Supplied maze dependency, in unpacked form
pac-man.py          Required one-argument launcher
config.json         Default game configuration
package.py          Offline release ZIP builder
Makefile            Installation, checks and packaging
Run Game.bat        Source launcher for Windows
```

Start from the root with `python pac-man.py config.json` or double-click `Run Game.bat`. For development tools, install the project in editable mode and run from the repository root. For example, use `python -m tools.capture`. Original art lives in the local `experiments/source_assets/` directory, outside the release package. Existing capture folders are under `artifacts/screenshots/` and `artifacts/previous-dist/`.

## Peer evaluation reading order

1. `pac-man.py` and `src/core/config.py` explain the required invocation and configuration validation.
2. `src/core/maze_adapter.py` and `src/core/maze.py` explain the assigned generator call, topology validation, and movement graph.
3. `src/core/engine.py` owns the fixed-step simulation, actors, collisions, collectibles, lives, timing, progression and cheat effects.
4. `src/app/application.py`, `screens.py`, `cheat_keys.py` and `highscores.py` handle input, game states, menus, the HUD, key preferences and score eligibility.
5. `src/app/moss_court.py`, `sunveil/temple.py`, `dungeon.py` and `classic_themes.py` show how immutable snapshots become a rendered game frame.
6. `src/adventure/encounters.py` provides the optional Adventure attack and trap policies.

See the [architecture](architecture.md), [subject checklist](requirements_checklist.md), and [progress log](PROGRESS.md).
