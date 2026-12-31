# Adventure asset backlog

Originals remain in `experiments/source_assets/`. The current renderer uses prepared PNG atlases in `assets/game/dungeon/` and shared UI bitmaps in `assets/game/`. The supplied artwork and current fallbacks remain usable. Redistribution rights are still unverified.

| Supplied source | Current use |
| --- | --- |
| `blocks.png`, `blocks2.png` | Floor materials, wall textures, caps and props. |
| `slime gums.png` | Slime pose frames and gems. |
| `Chibi Monster Enemy Concept Sheet-1.png` | Brute, beast and warlord poses. |
| `big boss.png` | Guardian pose and main-menu plate. |
| Three other Chibi sheets and three scene concepts | Alternate poses and camera, mood and palette references. |

## Requested additions

Counts are per direction unless marked as shared. Use transparent RGBA PNGs with a consistent anchor across frames. Here, **actor view** means an elevated front-three-quarter, 2.5D painted dungeon style with ground contact aligned to the current board. UP, RIGHT, DOWN and LEFT turn the same design without changing that camera. **Ground view** uses the same camera with a tile-center anchor. Priorities reflect Adventure readability, with P1 highest. No asset here blocks Classic or baseline Adventure movement.

| Character or object | Missing state or direction | Frames | Source dimensions | Angle and style | Recommended directory and filename | Priority | Current fallback |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Lantern courier | Finished idle and walk in all four directions; power overlay | 2 idle and 6 walk per direction; 3 power shared | 128×160 px | Actor view, visible lamp and cape | `experiments/source_assets/animation/courier/{idle,walk}_<direction>_NN.png`; `power_any_NN.png` | P1 | Prepared directional courier poses and power HUD |
| Slime | Four-facing bounce and frightened retreat | 4 bounce and 3 retreat per direction | 128×112 px | Actor view, translucent original body | `experiments/source_assets/animation/slime/{walk,frightened}_<direction>_NN.png` | P2 | Three supplied bounce poses, with prepared cool tint |
| Hammer brute | Four-facing walk and retreat; smash warning, impact and recovery | 6 walk, 4 retreat; 2 warning, 3 impact, 2 recovery | 160×176 px | Actor view, readable hammer swing | `experiments/source_assets/animation/brute/{walk,frightened,warning,attack,cooldown}_<direction>_NN.png` | P1 | Supplied brute pose and floor warning/impact marks |
| Silver beast | Four-facing walk, retreat, windup, charge and recovery | 6 walk, 4 retreat, 2 warning, 4 charge, 2 recovery | 176×160 px | Actor view, horns and charge silhouette | `experiments/source_assets/animation/beast/{walk,frightened,warning,attack,cooldown}_<direction>_NN.png` | P1 | Supplied beast pose, corridor marks and smooth charge motion |
| Ancient guardian | Four-facing stride, retreat, beam windup and firing | 6 walk, 4 retreat, 3 warning, 3 firing | 176×160 px | Actor view, articulated legs and visible emitter | `experiments/source_assets/animation/guardian/{walk,frightened,warning,attack}_<direction>_NN.png` | P1 | Supplied guardian pose and beam corridor marks |
| Demon warlord | Four-facing walk, retreat, windup, curse cast and recovery | 6 walk, 4 retreat, 3 warning, 3 cast, 2 recovery | 176×192 px | Actor view, original heavy silhouette | `experiments/source_assets/animation/warlord/{walk,frightened,warning,attack,cooldown}_<direction>_NN.png` | P1 | Supplied warlord pose and curse floor marks |
| All four non-slime monsters | Dedicated idle in all four directions; return-from-respawn effect | 2 idle per direction; 3 return shared | Same canvas as each actor | Actor view and unchanged anchor | `experiments/source_assets/animation/<actor>/idle_<direction>_NN.png`; `return_any_NN.png` | P3 | Static pose; hidden during the respawn timer |
| Corner relic | Pulse cycle | 4 shared | 96×96 px | Ground view, luminous crystal | `experiments/source_assets/animation/relic/idle_any_NN.png` | P3 | Prepared gold gem and outline |
| Ordinary gems | Optional shimmer for each current gem color | 3 shared per color | 64×64 px | Ground view, small readable facets | `experiments/source_assets/animation/gems/<color>_idle_any_NN.png` | P3 | Prepared static gems |
| Retractable spikes | Retracted, warning, rise and hold | 1 idle, 2 warning, 3 rise, 1 active shared | 128×96 px | Ground view, visible spike heads | `experiments/source_assets/animation/spikes/{idle,warning,attack,active}_any_NN.png` | P2 | Grid warning and active marks |
| Burning tiles and magic runes | Warning and active cycles for each effect | 3 warning and 4 active shared per effect | 128×96 px | Ground view, bright center and clear outline | `experiments/source_assets/animation/{fire,rune,curse}/{warning,active}_any_NN.png` | P2 | Per-effect warning and active marks |
| Wall-mounted darts | Four cardinal launcher poses and projectile frames | 1 launcher and 3 projectile per direction | 128×96 px launcher, 64×64 px projectile | Ground view aligned with the wall and corridor | `experiments/source_assets/animation/dart/{launcher,projectile}_<direction>_NN.png` | P2 | Wall-bounded corridor marks |
| Smash shockwave and guardian beam | Active overlay frames | 4 shared shockwave; 3 per cardinal beam | 128×96 px per affected tile | Ground view, tile-local effects | `experiments/source_assets/animation/smash/active_any_NN.png`; `experiments/source_assets/animation/beam/active_<direction>_NN.png` | P2 | Existing colored impact or beam marks |
| Ten dungeon environments | Dedicated floor, wall, corner and prop material for each theme | 3 floor, 2 wall, 1 corner, 2 prop tiles per theme | 128×96 px floor, 128×96 px walls and corners, 128×160 px props | Ground view, match each theme's palette and perspective | `experiments/source_assets/theme/<theme>/{floor,wall,corner,prop}_NN.png` | P3 | Baked material variants from two supplied atlases |

## Animation fallback design for M4

Add sprite clips to the Adventure art manifest keyed by actor, visual state and direction. Each clip lists ordered **atlas frame keys and positive per-frame durations in milliseconds**, with a loop flag. Each actor defines a static fallback, optionally with one still per direction. A clip resolves by exact state and direction, then the same state's shared `any` direction, then the direction's still or the actor's default still. A missing or empty clip uses its static fallback. A one-frame clip displays that frame for its entire lifetime. If a dedicated optional sprite has no usable still, leave the already-shipped placeholder visible.

The renderer derives position from immutable engine snapshots, and resolves visuals using paused simulation time. Clip timing must never decide movement, collision, damage or enemy state. Asset additions go through offline preparation and manifest updates. Prepare all sizes, directions and tints offline. At runtime select and copy existing frames; avoid rotation, mirroring, scaling or recoloring. Keep gameplay playable with the existing artwork.

## Moss Court boundary art audit

The supplied arch, arch-free woodland, mossy temple walls and corner pillars cover the pilot. The runtime keeps both supplied waterfalls in the arch-free scenery. The east and west cliff profiles use independently cropped stone faces and fitted moss caps from `wall1.png` and `blocks.png`. They would benefit from purpose-painted modules if the preview needs closer art matching. Keep the same straight, elevated frontal camera, orthogonal ground axes and natural woodland light for any additions. Export transparent RGBA PNGs with feathering on the exterior silhouette and a continuous maze-facing seam. Coordinates below refer to the source canvas.

| Element | Asset need or approved reuse | Canvas and placement anchor |
| --- | --- | --- |
| North | Supplied frontal temple masonry and mossy arch are in use. Optional cracked facade bays would add variety. | 384×256 px for a bay. Align the bottom face to the north edge and allow both bay ends to join flush. |
| East | Optional painted east cliff run with a left-facing retaining surface, moss cap and a waterfall-compatible upper profile. Use separate left and right reference views when authoring. | Three 192×256 px variants. Attach the inside edge on the left and tile along the vertical projection from the top endpoint. |
| West | Optional painted west cliff run with a right-facing retaining surface and locally painted highlights. | Three 192×256 px variants. Attach the inside edge on the right and tile from the top endpoint. |
| South | Optional low, uneven coping with chipped rock and moss kept primarily beyond the playable floor. | Three 384×120 px variants. Attach the upper edge to the southern boundary and keep any inward lip under one tenth of a tile. |
| Northwest | Existing ivy pillar joins the north facade to the west rock line. | Keep its existing ground anchor at the northwest logical vertex. |
| Northeast | Existing ivy pillar joins the north facade to the east rock line. | Keep its existing ground anchor at the northeast logical vertex. |
| Southwest | Existing ivy pillar joins the west rock line to the south coping. | Keep its existing ground anchor at the southwest logical vertex. |
| Southeast | Existing ivy pillar joins the east rock line to the south coping. | Keep its existing ground anchor at the southeast logical vertex. |

The four supplied pillars are sufficient for the current transitions. No dedicated corner artwork is requested.

The 1920×1080 composition study uses the five original sheets in `experiments/source_assets/lvl1/Moss_Court_Final_Environment_Kit/sprites/`. The mourning and orb figures use sheets 02 and 04 respectively. Sheet 05 supplies the illuminated windows and pool rims. Overlapping the supplied water surfaces makes one visible plunge pool on each side. The reference PNG is excluded from the composition path.

Classic Level 1's full-HD interior uses the stone from `experiments/source_assets/lvl1/Moss_Court_Interior_Wall_Kit/sprites/01_straight_walls.png`. The baker samples the middle capstones, both face courses, ivy and the narrow vertical stones. It builds the 15 terminal, straight, elbow and junction silhouettes from the existing edge bitmasks using the kit README's procedural option. The bolt-on end piers and surrounding matte are excluded. The handoff's reference image supplies visual direction only.

The runed stone source is `experiments/source_assets/lvl1/final_blocks.png`, a 1536×1024 RGB sheet with a baked background. The six alpha cutouts retain the supplied colors and their original proportions. The runtime atlas registers the photographed top and front faces to the existing cross-section. The horizontal and vertical modules supply the straight runs. The two corner modules supply the left and right elbows, the T module supplies branches, and the terminal module supplies closed ends. Missing south-facing and four-way combinations use those same photographed planes around the shared center, keeping the carved symbols upright.

The six-module wall-run study reads the archived source PNGs directly in a standalone script. The current game uses the earlier interior wall atlas restored after the runed-stone review.
