# Adventure asset backlog

Originals remain in `Assets/`. The current renderer uses prepared PNG atlases in `adventure/art/` and shared UI bitmaps in `app/art/`. The supplied artwork and current fallbacks remain usable. Redistribution rights are still unverified.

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
| Lantern courier | Finished idle and walk in all four directions; power overlay | 2 idle and 6 walk per direction; 3 power shared | 128×160 px | Actor view, visible lamp and cape | `Assets/animation/courier/{idle,walk}_<direction>_NN.png`; `power_any_NN.png` | P1 | Prepared directional courier poses and power HUD |
| Slime | Four-facing bounce and frightened retreat | 4 bounce and 3 retreat per direction | 128×112 px | Actor view, translucent original body | `Assets/animation/slime/{walk,frightened}_<direction>_NN.png` | P2 | Three supplied bounce poses, with prepared cool tint |
| Hammer brute | Four-facing walk and retreat; smash warning, impact and recovery | 6 walk, 4 retreat; 2 warning, 3 impact, 2 recovery | 160×176 px | Actor view, readable hammer swing | `Assets/animation/brute/{walk,frightened,warning,attack,cooldown}_<direction>_NN.png` | P1 | Supplied brute pose and floor warning/impact marks |
| Silver beast | Four-facing walk, retreat, windup, charge and recovery | 6 walk, 4 retreat, 2 warning, 4 charge, 2 recovery | 176×160 px | Actor view, horns and charge silhouette | `Assets/animation/beast/{walk,frightened,warning,attack,cooldown}_<direction>_NN.png` | P1 | Supplied beast pose, corridor marks and smooth charge motion |
| Ancient guardian | Four-facing stride, retreat, beam windup and firing | 6 walk, 4 retreat, 3 warning, 3 firing | 176×160 px | Actor view, articulated legs and visible emitter | `Assets/animation/guardian/{walk,frightened,warning,attack}_<direction>_NN.png` | P1 | Supplied guardian pose and beam corridor marks |
| Demon warlord | Four-facing walk, retreat, windup, curse cast and recovery | 6 walk, 4 retreat, 3 warning, 3 cast, 2 recovery | 176×192 px | Actor view, original heavy silhouette | `Assets/animation/warlord/{walk,frightened,warning,attack,cooldown}_<direction>_NN.png` | P1 | Supplied warlord pose and curse floor marks |
| All four non-slime monsters | Dedicated idle in all four directions; return-from-respawn effect | 2 idle per direction; 3 return shared | Same canvas as each actor | Actor view and unchanged anchor | `Assets/animation/<actor>/idle_<direction>_NN.png`; `return_any_NN.png` | P3 | Static pose; hidden during the respawn timer |
| Corner relic | Pulse cycle | 4 shared | 96×96 px | Ground view, luminous crystal | `Assets/animation/relic/idle_any_NN.png` | P3 | Prepared gold gem and outline |
| Ordinary gems | Optional shimmer for each current gem color | 3 shared per color | 64×64 px | Ground view, small readable facets | `Assets/animation/gems/<color>_idle_any_NN.png` | P3 | Prepared static gems |
| Retractable spikes | Retracted, warning, rise and hold | 1 idle, 2 warning, 3 rise, 1 active shared | 128×96 px | Ground view, visible spike heads | `Assets/animation/spikes/{idle,warning,attack,active}_any_NN.png` | P2 | Grid warning and active marks |
| Burning tiles and magic runes | Warning and active cycles for each effect | 3 warning and 4 active shared per effect | 128×96 px | Ground view, bright center and clear outline | `Assets/animation/{fire,rune,curse}/{warning,active}_any_NN.png` | P2 | Per-effect warning and active marks |
| Wall-mounted darts | Four cardinal launcher poses and projectile frames | 1 launcher and 3 projectile per direction | 128×96 px launcher, 64×64 px projectile | Ground view aligned with the wall and corridor | `Assets/animation/dart/{launcher,projectile}_<direction>_NN.png` | P2 | Wall-bounded corridor marks |
| Smash shockwave and guardian beam | Active overlay frames | 4 shared shockwave; 3 per cardinal beam | 128×96 px per affected tile | Ground view, tile-local effects | `Assets/animation/smash/active_any_NN.png`; `Assets/animation/beam/active_<direction>_NN.png` | P2 | Existing colored impact or beam marks |
| Ten dungeon environments | Dedicated floor, wall, corner and prop material for each theme | 3 floor, 2 wall, 1 corner, 2 prop tiles per theme | 128×96 px floor, 128×96 px walls and corners, 128×160 px props | Ground view, match each theme's palette and perspective | `Assets/theme/<theme>/{floor,wall,corner,prop}_NN.png` | P3 | Baked material variants from two supplied atlases |

## Animation fallback design for M4

Add sprite clips to the Adventure art manifest keyed by actor, visual state and direction. Each clip lists ordered **atlas frame keys and positive per-frame durations in milliseconds**, with a loop flag. Each actor defines a static fallback, optionally with one still per direction. A clip resolves by exact state and direction, then the same state's shared `any` direction, then the direction's still or the actor's default still. A missing or empty clip uses its static fallback. A one-frame clip displays that frame for its entire lifetime. If a dedicated optional sprite has no usable still, leave the already-shipped placeholder visible.

The renderer derives position from immutable engine snapshots, and resolves visuals using paused simulation time. Clip timing must never decide movement, collision, damage or enemy state. Asset additions go through offline preparation and manifest updates. Prepare all sizes, directions and tints offline. At runtime select and copy existing frames; avoid rotation, mirroring, scaling or recoloring. Keep gameplay playable with the existing artwork.
