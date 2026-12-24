# Relic Run project specification

The local Pacman.pdf v1.0.0 is the mandatory requirements source. The original project brief supplies the additional mode, art, mechanics, and delivery requirements below.

## Mandatory Classic baseline

| Area | Requirement |
| --- | --- |
| Launch and configuration | `python3 pac-man.py config.json` with one JSON file argument. Ignore whole-line hash comments and unknown keys. Default missing or invalid values with clear messages. Handle launch and dependency failures without tracebacks. |
| Maze and campaign | Use the assigned A-Maze-ing package unchanged with `perfect=False`. Use a fixed first seed and random subsequent seeds. At least ten levels with configurable dimensions and deadlines. A handcrafted fixture is allowed only as an explicitly chosen development preview. |
| Actors and movement | Player starts in the center, moves along four cardinal directions and cannot cross walls. Four enemies start in the corners, chase normally, flee when edible and return to their corners after a configurable respawn delay. |
| Collectibles and progression | Ordinary gems across corridors, four corner relics, timed power and configurable rewards. Three lives by default, respawn at center on loss, retain score and lives across stages, advance after ordinary gems are cleared. A timeout costs a life and renews the timer by project choice. |
| UI and scores | Main menu, instructions, top ten, gameplay HUD, pause and resume or return to menu, win/loss results, name entry and final score. Keep a persistent top ten of nonnegative scores. Names are at most ten letters, digits or spaces. |
| Review | Config-gated invincibility, skip, enemy freeze, extra life, speed, and power. |
| Engineering and deliverables | Python 3.10+, object-oriented modular design, type hints, PEP 257, Flake8, Mypy, pytest for development, required Makefile rules, Git, English README, project management records and a reproducible root packaging script. Use only graphical calls with an applicable MiniLibX equivalent. |
| Platform | Target Fedora GNOME on Wayland without administrator access. Support Windows and other Linux distributions where practical. The subject requires a free private/unlisted platform build. Publication needs explicit user authorization. |

## Adventure scope

- Share the same engine and game rules with Classic. Classic must be runnable and testable independently of Adventure modules.
- Use original imagery and layouts with a fixed elevated top-down camera, textured floors, visible wall faces and corners, ground anchors, depth occlusion, animated sprites, readable gems and a heart/time/score/stage/gem/power HUD. Keep the gameplay grid two-dimensional.
- Give the ten stages distinct tile treatments, palettes, decorations, collectible appearances, rosters and UI accents. The planned progression is Forest Sanctuary, Ancient Ruins, Royal Castle, Poison Caverns, Frozen Temple, Desert Tomb, Volcanic Forge, Forgotten Observatory, Shadow Crypt and Demon Fortress.
- Four active enemies per stage come from the slime, hammer brute, silver beast, ancient guardian and demon warlord roster. The brute warns then smashes reachable cells. The beast charges down an unobstructed corridor. The guardian warns then beams through valid cells. The warlord warns and activates a limited set of cells. Power suspends harmful attacks and hazards.
- Optional traps include retractable spikes, burning tiles, timed magic, and wall-mounted projectiles where corridors support them. Warnings, periodicity, wall bounds, pause behavior and stage completability are required. Trap and enemy ability controls are independent. Classic has both disabled.
- Smooth motion is independent of animation. Adventure uses data-driven clips with configurable frame timing, optional states and directions, single-frame support and static fallbacks. Add frames through assets and manifests, bake transforms offline, and use existing artwork until replacements are provided. Keep the [asset backlog](docs/missing_assets.md) current.
- Developer 1 owns Adventure visuals and optional encounters. Developer 2 owns the core, Classic, maze integration, app, scores and packaging. See [team responsibilities](docs/team.md).

Use [ROADMAP.md](ROADMAP.md) for acceptance and [PROGRESS.md](PROGRESS.md) for current evidence.

## Isolated visual target

M4 is paused for an independently runnable 7 × 7 visual target. The study has basic movement and uses the supplied sprite sheets. Integration requires visual approval. See [the prototype audit](prototypes/visual_target/ASSET_AUDIT.md).

## Approved single-level pilot

Moss Court is the approved visual foundation. Apply it to Classic stage one for review. Build wall sockets from generated maze edges and read gameplay only from immutable snapshots. Select player2.png for normal play and player1.png during existing Super Gum power. Expansion beyond this pilot requires separate approval.
