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
- Smooth motion is independent of animation. Adventure uses data-driven clips with configurable frame timing, optional states and directions, single-frame support and static fallbacks. Add frames through assets and manifests, bake transforms offline, and use existing artwork until replacements are provided. Keep the [asset backlog](missing_assets.md) current.
- Developer 1 owns Adventure visuals and optional encounters. Developer 2 owns the core, Classic, maze integration, app, scores and packaging. See [team responsibilities](docs/team.md).

Use [ROADMAP.md](ROADMAP.md) for acceptance and [PROGRESS.md](PROGRESS.md) for current evidence.

## Isolated visual target

M4 is paused for an independently runnable 7 × 7 visual target. The study has basic movement and uses the supplied sprite sheets. Integration requires visual approval. See [the prototype audit](../experiments/visual_target/ASSET_AUDIT.md).

## Approved single-level pilot

Moss Court is the approved visual foundation. Apply it to Classic stage one for review. Build wall sockets from generated maze edges and read gameplay only from immutable snapshots. Select player2.png for normal play and player1.png during existing Super Gum power. Expansion beyond this pilot requires separate approval.

## Classic Level 3 visual review

Whisperwood uses a generated 13×8 maze and the shared Classic camera, actor scales and HUD. Keep the forest scenery independent of topology. Keep the engraved forest motifs and leave the former diamond caps plain. Levels 1 and 2 retain their approved presentation.

## Classic Level 4 visual review

Duskwood Hollow shares Whisperwood's 13×8 projection, exterior margins, wall geometry, character scales and five forest engravings. Use darker woodland scenery with owl guardians and a lantern-lit gate. Keep the wall turns plain without diamond ornaments.

## Classic Levels 5 and 6 visual review

Crystalfall Cavern uses a 13×8 live maze, a crystal waterfall surround and framed amethyst ornaments. Emberdeep Mine uses a 15×9 live maze, a timbered railway surround and copper crossed pickaxes. Both retain the 1430×592 visible field, shared camera, sprites, four corner powers, HUD and game rules. Review native 1920×1080 captures before committing.

## Classic Levels 7 and 8 visual review

Use the stage numbers on the supplied desert concepts. Stage 7 features the sun temple, lions and stepped carvings. Stage 8 features the twilight ruins, falcons, wind emblems and wave carvings. Both use the existing 15×9 campaign grid, Level 6 registration and shared gameplay systems. Provide native 1920×1080 captures for approval before committing.

## Classic Levels 9 and 10 visual review

The storm fortress is Level 9. Reserve the dragon guardians, royal banners and crown throne for Level 10. Keep the existing generated 17×10 boards, four corner powers and shared Classic HUD and controls. Review real 1920×1080 gameplay captures before committing.

## Classic ornament review

Use the approved relief designs across all ten Classic stages. The four golden leaves on Level 3 occupy a carved quatrefoil without the earlier diamond. Target 5% crests and 5% engravings, keeping the original wall footprints, depth order, projection and game state. Validate 1920×1080 and 960×600 against gameplay baselines. See classic_themes.md for asset provenance and sizing.

### Classic enemy personalities

Classic 1 and 2 opt into separate personality and difficulty tables. Levels 3–10 have proposed progression values only and keep their existing AI until approved. Interceptors may use observed heading, remembered cells and legal maze paths. They cannot inspect buffered input or track an unseen player. See [enemy tuning](enemy_ai.md).
