# Classic enemy AI

The four slots run clockwise from the northwest corner. Profile names are gameplay roles. Black Guard uses the existing Obsidian Guard sprite. Normal Bat, Skeletal Warrior, Ice Bat and Cursed Creature use Nightwing, Bone Sentinel, Frostwing and Hex Wraith respectively.

## Configuration

- [difficulty.py](../src/core/difficulty.py) holds the ten level records. Reach in cells and angle in degrees add to the existing config.json enemy_range and enemy_fov. Reaction and memory are seconds. Pace multiplies each original slot speed. Horizon limits legal lookahead in cells.
- [personalities.py](../src/core/personalities.py) maps each enabled stage to four immutable profiles. Memory, pace and reaction multiply their level values. Personal angle adds to the cone, capped at 360 degrees. Restart after tuning.
- Only Classic 1 and 2 opt in. Adventure and Classic 3–10 keep baseline behavior. Adding a roster activates its difficulty record. Entries 3–10 are planned and unbalanced.

| Stage | Default sight | Acquisition | Memory base | Pace | Horizon |
|---|---|---|---|---|---|
| 1 | 3 cells, 120° | 150 ms | 1.50 s | 1.00 | 1 |
| 2 | 3.35 cells, 128° | 120 ms | 1.75 s | 1.04 | 2 |

| Stage | Role | Search limit | Behavior |
|---|---|---|---|
| 1 | Green Slime | 0.63 s | Seeded random walks, quick return to patrol |
| 1 | Red Brute | 2.475 s | Follows and watches the last confirmed cell |
| 1 | Fire Slime | 1.50 s | 67.5 ms reaction, 30% extra speed for 420 ms every 1.8 s while chasing. Leaves a vacant clue immediately |
| 1 | Black Guard | 1.80 s | Leads a moving target by one open edge |
| 2 | Normal Bat | 1.75 s | 168° vision, 8% extra pace, favors least visited exits |
| 2 | Skeletal Warrior | 2.975 s | Sweeps less visited corridors after reaching the clue |
| 2 | Ice Bat | 2.1875 s | Aims for the first junction ahead and waits there during search |
| 2 | Cursed Creature | 2.45 s | Predicts exits around bends using connectivity, heading and distance from itself |

## Execution

Engine.detect uses core.sight.visible every active tick. First contact requires uninterrupted exposure. A remembered target can be reacquired immediately. A visible moving player's heading and cell feed forecast. Losing sight locks the last forecast until expiry. No hidden position or queued turn enters prediction. The debug renderer reads the same resolved sight from the snapshot. Amber means confirmed chase, including the normal 10% pursuit bonus.

Engine.enemy_step chooses an open edge at each center. It prioritizes direct contact within one edge and uses Maze.distances for longer paths, caching up to 16 destination maps per board. Patrol avoids immediate reversals where possible. Super Gum clears observations and uses the original player-distance escape rule and frightened speed. Respawn resets memory, visits and burst timers at the assigned home.

## Repeatable comparison

Run tools/compare_patrols.py from the project root with src on PYTHONPATH and the assigned wheel installed. Both rosters traverse the same eight 11×7 boards (seeds 42–49), six deterministic walks per board, 12 seconds each. Invincibility prevents resets. The input driver avoids power gems. First contact after spawn protection is capped at 12 seconds. Contact entries include shielded overlaps and are not deaths.

| Roster | Mean time with any chase | Contact entries | Mean first unshielded contact |
|---|---|---|---|
| 1 | 1.62 s | 204 | 4.41 s |
| 2 | 2.30 s | 232 | 3.73 s |

Individual routes vary. In a separate 32-walk check on seed 42, contacts fell from 149 to 116 even as chase time rose. These are pressure measurements, not player win rates.

## Short-term navigation

Classic 1 and 2 record the last 24 departures per enemy, reset on respawn. Stationary frames never age the history. At a fork, core/navigation.py excludes the continuation of a repeated even-length cycle (2–12 steps) when another forward exit exists. Patrol ranks cells by recent visits. Random patrols break ties using their seeded stream. The scout chooses consistently. Pursuit, power escape and ambush holds take priority. Search routes to a clue only use visits to break equivalent shortest-path ties.

The warrior prefers fresh straight corridors. If surrounded by familiar cells, breadth-first search locates the nearest fresh branch. After reaching a clue, it searches within three legal edges of the last observation until memory expires or no fresh forward route remains, then resumes unrestricted exploration. The search has no player input. No route changes happen mid-edge. The paired difficulty figures above predate this navigation update.
