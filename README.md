*This activity has been created as part of the 42 curriculum by <login1>, <login2>.*

# Relic Run

## Description

Relic Run is an original two-mode maze chase. Classic uses a geometric arcade grid. Adventure follows a lantern courier through ten textured dungeons, with telegraphed monsters and traps. Both modes share movement, collision, collectible, life and campaign rules.

## Instructions

Python 3.10 or later is required. Use only Pygame Community Edition in this virtual environment.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install wheel
mkdir -p dist
python -m wheel pack Pacman.whl --dest-dir dist
make install MAZE_WHEEL=dist/mazegenerator-2.1.0-py3-none-any.whl
python3 pac-man.py config.json
```

The `Pacman.whl/` directory is the unpacked assigned package. If you already have its installable wheel, pass that path to `make install` and skip the repacking steps. On Windows PowerShell, activate with `./.venv/Scripts/Activate.ps1`, create `dist` using `New-Item -ItemType Directory -Force dist`, and use the same pip and wheel commands. Replace the Makefile step with `python -m pip install -e '.[dev]' dist/mazegenerator-2.1.0-py3-none-any.whl` and launch with `python pac-man.py config.json`.

For an explicit development fixture preview, launch `python3 pac-man.py preview.json`. This uses a static 9×7 board, repeats it for every stage, and skips score recording. The default launch loads the external package.

| Key | Action |
| --- | --- |
| Up / Down, Enter | Choose menu options |
| Arrow keys or WASD | Move and buffer the next legal turn |
| Esc or P | Pause or resume |
| F11 | Switch between fullscreen and a window |
| Esc | Return from information or score entry |
| F3 (default) | Toggle Cheat Mode during a run |

Clear the ordinary gems to advance. Four corner relics score more and temporarily make monsters edible. Timeouts cost a life and restart the stage clock. Adventure attacks and traps have a visible warning before damage becomes active.

The game starts fullscreen when the desktop can fit the 1100x740 interface. Press F11 to switch to a window.

### Cheat Mode

Cheat Mode can be toggled using F3 by default. This key can be changed in Settings. Choose **Change key**, then press an unused letter or function key. **Restore default (F3)** saves the original binding. Movement, pause, fullscreen, visual preview and numeric cheat controls are reserved. The binding is saved beside the highscore file in a file ending in `.keybindings.json`.

| Key | Action while Cheat Mode is active |
| --- | --- |
| 1 | Toggle invincibility |
| 2 | Skip the current level |
| 3 | Toggle enemy freeze |
| 4 | Add one life |
| 5 | Toggle 2x player speed |
| 6 | Activate Super Gum |
| 7 | Toggle the stage timer freeze |
| 8 | Restart the same maze with fresh collectibles and a fresh timer |
| 9 | Enter level selection while playing. Press 1–9 or 0 for level 10 as often as needed. Esc exits and restores the normal cheat shortcuts. |
| 0 | Clear persistent cheat effects |

Classic shows the configured key and all ten shortcuts at the bottom while Cheat Mode is enabled. After five seconds without a digit, the panel slides down to show just the keys and icons. The next digit raises it and acts immediately. Gold icons show active effects and briefly highlight one-shot actions. The sword meter below the clock tracks Super Gum time. The Instructions screen lists all shortcuts. Adventure keeps its footer bar. The number row and numeric keypad both work. Restarting or selecting a level carries over score and lives. Switching off Cheat Mode clears all persistent cheat effects, including extra Super Gum time granted through cheats. A run becomes permanently unranked once a cheat is applied, and its score cannot be submitted.

## Configuration

One JSON file is required. Whole lines starting with a hash after optional whitespace are ignored. Unknown keys are ignored. Invalid values produce diagnostics and use safe defaults. An unreadable file or malformed JSON produces a clean launch error.

| Key | Default | Accepted |
| --- | --- | --- |
| width / height | 15 / 11 | Integers 9–27 / 7–19 |
| level_max_time | 110 | 15–900 seconds |
| levels | 10 inherited stages | Up to 40 objects overriding dimensions or time. Short lists are padded to ten. |
| seed | 42 | First-stage integer from 0 to 2⁶³−1 |
| lives | 3 | 1–9 |
| points_per_pacgum / points_per_super_pacgum / points_per_ghost | 10 / 50 / 200 | Nonnegative integers up to 10000 |
| power_seconds / respawn_seconds | 8 / 6 | 1–60 / 1–90 |
| warlord_cooldown | 12 | 3–60 seconds |
| cheat_mode | false | Boolean. Start each run with Cheat Mode enabled. |
| enable_traps / enable_enemy_abilities | true / true | Adventure-only switches |
| maze_source | external | external or fixture |
| highscore_filename | highscores.json | File path relative to the config directory, or an absolute path |

For example, set `"levels": [{"width": 17, "height": 13, "level_max_time": 140}]` to override the first stage. The configuration ranges reflect the tested maze dimensions.

## Highscore

The game loads a JSON top ten at startup and adds qualifying scores at game end. One list includes a mode column. Names use 1–10 ASCII letters, digits or spaces and must contain visible text. Scores are nonnegative integers. The file is written to a temporary sibling and then atomically replaced to protect the previous table from partial writes. Missing or invalid data is recoverable. Ties keep earlier entries first. Fixture and review-assisted runs are unranked.

## Maze Generation

The adapter calls the assigned `mazegenerator.MazeGenerator` constructor with `perfect=False` and validates the north/east/south/west wall masks from its `.maze` property. The first-stage seed is fixed by config, including zero, and later seeds are randomly drawn for each run. Validation covers dimensions, reciprocal edges, outer boundaries, connected corridors and the five spawns. When the provider's pattern blocks the preferred cell, an equally central open cell is used. Small boards may emit the provider's informational notice about omitting the pattern. See [project status](docs/PROGRESS.md) for test evidence.

## Implementation

The window polls input, advances the engine at 120 Hz using elapsed monotonic time, and paints immutable snapshots at up to 60 FPS. The engine resolves collectible effects before actor contact. It caches a breadth-first search from the player’s cell and reuses it until that cell changes. Attack plans and trap markers are wall-aware and resolved in the core. Pause stops simulation clocks. Prepared image variants keep asset scaling and text generation out of the running game.

## General Software Architecture

`pac-man.py` loads settings and starts `app.Application`. The application injects a maze adapter and optional Adventure encounters into `core.Engine`, and chooses a renderer through a shared protocol. Classic can run with the Adventure Python package absent. See the [architecture diagram](docs/architecture.md) and [graphics audit](docs/graphics_compatibility.md).

## Packaging

Run `python package.py dist/mazegenerator-2.1.0-py3-none-any.whl` inside a virtual environment on each target platform. The ZIP includes launch scripts, prepared assets, config, offline wheels and play instructions. Use the same `--wheelhouse` input to reproduce the ZIP byte for byte. The output name identifies the platform and Python ABI. On that platform, use matching Python and launch.bat or launch.sh. The ZIP packages the runtime modules under `src/` and prepared resources under `assets/`. The private/unlisted upload requires publication authorization and artwork rights confirmation.

## Project Management

Start with the [project specification](docs/PROJECT_SPEC.md), [roadmap](docs/ROADMAP.md), and [progress](docs/PROGRESS.md). See the [timeline](docs/timeline.md), [requirements](docs/requirements_checklist.md), [decisions](docs/decisions.md), [risks](docs/risk_analysis.md), [team responsibilities](docs/team.md), and [test plan](docs/test_plan.md).

See the [repository map and peer evaluation guide](docs/repository_layout.md).

## Resources

- [Python standard library](https://docs.python.org/3/library/)
- [Pygame Community Edition](https://pyga.me/docs/)
- [42 MiniLibX](https://github.com/42school/mlx_CLXV)
- Local assignment PDF and the assigned maze package README.

Codex analyzed the assignment, scaffolded the architecture, implemented both modes and the packaging workflow, prepared supplied art, and wrote and ran verification. The team should peer-review the code and be prepared to explain or change the simulation, adapter and rendering boundary during defense.
