*This activity has been created as part of the 42 curriculum by <login1>, <login2>.*

# Relic Run

## Description

Relic Run is an original two-mode maze chase. Classic uses a geometric arcade grid. Adventure follows a lantern courier through ten textured dungeons, with telegraphed monsters and traps. Both modes share movement, collision, collectible, life and campaign rules.

## Instructions

Python 3.10 or later is required. Use only Pygame Community Edition in this virtual environment.

```sh
python3 -m venv .venv
source .venv/bin/activate
make install MAZE_WHEEL=/path/to/assigned/mazegen-0.1.0-py3-none-any.whl
python3 pac-man.py config.json
```

On Windows PowerShell, activate with `./.venv/Scripts/Activate.ps1`, install with `python -m pip install -e '.[dev]' path/to/mazegen-0.1.0-py3-none-any.whl`, and run `python pac-man.py config.json`. Use `python -m pip wheel --wheel-dir wheels /path/to/assigned/checkout` to build the wheel from its existing checkout if the assigned group supplied source.

For an explicit development fixture preview, launch `python3 pac-man.py preview.json`. This uses a static 9×7 board, repeats it for every stage, and skips score recording. The default launch loads the external package.

| Key | Action |
| --- | --- |
| Up / Down, Enter | Choose menu options |
| Arrow keys or WASD | Move and buffer the next legal turn |
| Esc or P | Pause or resume |
| Esc | Return from information or score entry |
| F1–F6 | Invincibility, skip, freeze, add life, speed, power when enabled |

Clear the ordinary gems to advance. Four corner relics score more and temporarily make monsters edible. Timeouts cost a life and restart the stage clock. Adventure attacks and traps have a visible warning before damage becomes active.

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
| cheat_mode | false | Boolean |
| enable_traps / enable_enemy_abilities | true / true | Adventure-only switches |
| maze_source | external | external or fixture |
| highscore_filename | highscores.json | File path relative to the config directory, or an absolute path |

For example, set `"levels": [{"width": 17, "height": 13, "level_max_time": 140}]` to override the first stage. Extreme dimensions depend on the assigned generator's acceptance.

## Highscore

The game loads a JSON top ten at startup and adds qualifying scores at game end. One list includes a mode column. Names use 1–10 ASCII letters, digits or spaces and must contain visible text. Scores are nonnegative integers. The file is written to a temporary sibling and then atomically replaced to protect the previous table from partial writes. Missing or invalid data is recoverable. Ties keep earlier entries first. Fixture and review-assisted runs are unranked.

## Maze Generation

The adapter imports `mazegen.Config` and `mazegen.MazeGenerator`, passes `perfect=False`, and validates the returned north/east/south/west wall masks. The first seed is fixed by config and later seeds are randomly drawn for each run. Validation covers requested dimensions, reciprocal edges, outer boundaries, connected corridors and all five spawn positions. The locally verified source is the unchanged `D:/amazing` checkout at `5454f3c`. The unpacked mazegenerator 2.1.0 distribution under Pacman.whl has a different API. See [project status](PROGRESS.md) for the pending assigned-package integration.

## Implementation

The window polls input, advances the engine at 120 Hz using elapsed monotonic time, and paints immutable snapshots at up to 60 FPS. The engine resolves collectible effects before actor contact. It caches a breadth-first search from the player’s cell and reuses it until that cell changes. Attack plans and trap markers are wall-aware and resolved in the core. Pause stops simulation clocks. Prepared image variants keep asset scaling and text generation out of the running game.

## General Software Architecture

`pac-man.py` loads settings and starts `app.Application`. The application injects a maze adapter and optional Adventure encounters into `core.Engine`, and chooses a renderer through a shared protocol. Classic can run with the Adventure Python package absent. See the [architecture diagram](docs/architecture.md) and [graphics audit](docs/graphics_compatibility.md).

## Packaging

Run `python package.py /path/to/assigned/mazegen-0.1.0-py3-none-any.whl` inside a virtual environment on each target platform. The ZIP includes launch scripts, prepared assets, config, offline wheels and play instructions. Use the same `--wheelhouse` input to reproduce the ZIP byte for byte. The output name identifies the platform and Python ABI. On that platform, use matching Python and launch.bat or launch.sh. The packaging script and a clean install still require verification. The private/unlisted upload requires publication authorization and artwork rights confirmation.

## Project Management

Start with the [project specification](PROJECT_SPEC.md), [roadmap](ROADMAP.md), and [progress](PROGRESS.md). See the [timeline](docs/timeline.md), [requirements](docs/requirements_checklist.md), [decisions](docs/decisions.md), [risks](docs/risk_analysis.md), [team responsibilities](docs/team.md), and [test plan](docs/test_plan.md).

## Resources

- [Python standard library](https://docs.python.org/3/library/)
- [Pygame Community Edition](https://pyga.me/docs/)
- [42 MiniLibX](https://github.com/42school/mlx_CLXV)
- Local assignment PDF and the assigned maze package README.

Codex analyzed the assignment, scaffolded the architecture, implemented both modes and the packaging workflow, prepared supplied art, and wrote and ran verification. The team should peer-review the code and be prepared to explain or change the simulation, adapter and rendering boundary during defense.
