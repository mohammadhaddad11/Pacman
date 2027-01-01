"""Run the shared fixed-step maze-chase simulation."""
from dataclasses import dataclass, field
from enum import Enum
from math import hypot
from random import Random
from typing import Protocol

from core.config import Config
from core.difficulty import DEFAULT, DIFFICULTY
from core.personalities import (
    ROSTERS, STANDARD, Profile, Sight, Strategy, cone,
    forecast,
)
from core.navigation import frontier, patrol_exits
from core.sight import tile, visible
from core.maze import Cell, Direction, Maze
from core.maze_adapter import MazeSource

STEP = 1 / 120
PLAYER_STEP = 0.155
ENEMY_STEPS = (0.33, 0.36, 0.39, 0.42)


class Phase(Enum):
    """Campaign lifecycle."""

    PLAY = "play"
    PAUSE = "pause"
    WIN = "win"
    LOSS = "loss"


class EnemyState(Enum):
    """Enemy states exposed to the renderer."""

    WANDER = "wander"
    SEARCH = "search"
    CHASE = "chase"
    WARNING = "warning"
    ATTACK = "attack"
    COOLDOWN = "cooldown"
    FRIGHTENED = "frightened"
    RESPAWNING = "respawning"


class Cheat(Enum):
    """Commands accepted when review helpers are enabled."""

    SAFE = "invincible"
    SKIP = "skip"
    FREEZE = "freeze"
    LIFE = "life"
    SPEED = "speed"
    POWER = "power"
    TIMER = "timer"
    RESTART = "restart"
    RESET = "reset"


@dataclass(frozen=True)
class Mark:
    """A named ground effect and its threat phase."""

    cells: tuple[Cell, ...]
    kind: str
    active: bool


@dataclass(frozen=True)
class Attack:
    """An optional enemy maneuver proposed by an encounter policy."""

    mark: str
    cells: tuple[Cell, ...]
    warning: float
    duration: float
    cooldown: float
    charge: tuple[Cell, ...] = ()


class Encounter(Protocol):
    """Optional adventure behavior behind a coordinate-only boundary."""

    def attack(self, slot: int, maze: Maze, origin: Cell,
               player: Cell) -> Attack | None:
        """Propose an attack for a ready enemy."""
        ...

    def marks(self, maze: Maze, time: float) -> tuple[Mark, ...]:
        """Describe environmental hazard warning and active cells."""
        ...


@dataclass
class Motion:
    """An actor crossing one open edge at a time."""

    cell: Cell
    target: Cell | None = None
    progress: float = 0
    facing: Direction = Direction.DOWN

    def begin(self, cell: Cell) -> None:
        """Start moving to an adjacent cell."""
        if cell != self.cell:
            self.target = cell
            self.progress = 0
            for direction in Direction:
                if direction.from_cell(self.cell) == cell:
                    self.facing = direction
                    break

    def advance(self, amount: float) -> bool:
        """Advance within the edge and report arrival at a cell center."""
        if self.target is None:
            return False
        self.progress += amount
        if self.progress + 1e-9 < 1:
            return False
        self.cell = self.target
        self.target = None
        self.progress = 0
        return True

    @property
    def position(self) -> tuple[float, float]:
        """Return interpolated row and column."""
        row, col = self.cell
        if self.target is None:
            return float(row), float(col)
        dr = self.target[0] - row
        dc = self.target[1] - col
        return row + dr * self.progress, col + dc * self.progress


@dataclass
class Enemy:
    """Runtime movement, cooldown and respawn data for one enemy."""

    home: Cell
    body: Motion = field(init=False)
    respawn_at: float = 0
    ready_at: float = 0
    pending: Attack | None = None
    warning_until: float = 0
    attack_until: float = 0
    charge_index: int = 0
    mode: EnemyState = EnemyState.WANDER
    seen: Cell | None = None
    expires: float = 0
    previous: Cell | None = None
    profile: Profile = STANDARD
    sight: Sight | None = None
    goal: Cell | None = None
    noticed: float | None = None
    burst_until: float = 0
    burst_ready: float = 0
    trail: list[Cell] = field(default_factory=list)
    sweeping: bool = False

    def forget(self) -> None:
        """Drop the observation and any unfinished reaction or pursuit."""
        self.noticed = self.seen = self.goal = None
        self.sweeping = False
        self.burst_until = 0
        self.mode = EnemyState.WANDER

    def __post_init__(self) -> None:
        """Begin at the assigned corner."""
        self.body = Motion(self.home)


@dataclass(frozen=True)
class ActorView:
    """A renderer-facing actor pose."""

    row: float
    col: float
    direction: Direction
    state: EnemyState = EnemyState.CHASE
    sight: Sight | None = None


@dataclass(frozen=True)
class Snapshot:
    """Read-only scene state shared by both presentation modes."""

    maze: Maze
    player: ActorView
    enemies: tuple[ActorView, ...]
    gums: frozenset[Cell]
    supers: frozenset[Cell]
    marks: tuple[Mark, ...]
    score: int
    lives: int
    level: int
    total: int
    remaining: float
    power: float
    time: float
    shielded: bool
    phase: Phase
    started: bool
    cheats: tuple[str, ...]


class Engine:
    """Own movement, scoring, damage, and stage transitions."""

    def __init__(self, config: Config, source: MazeSource,
                 encounters: tuple[Encounter, ...] = (),
                 rng: Random | None = None) -> None:
        """Prepare level one and preserve the injected maze source."""
        self.config, self.source = config, source
        self.encounters = encounters
        self.rng = rng if rng is not None else Random()
        self.level = 0
        self.score, self.lives = 0, config.lives
        self.cheat_enabled = config.cheat_mode
        self.safe = self.freeze = self.fast = False
        self.assisted = False
        self.frozen_remaining: float | None = None
        self.phase = Phase.PLAY
        self.reset_level()

    def reset_level(self, reuse_maze: bool = False) -> None:
        """Load all stage-local state after validating the new maze."""
        level = self.config.levels[self.level]
        if not reuse_maze:
            seed = (self.config.seed if not self.level
                    else self.rng.randrange(1, 2**63))
            self.maze = self.source.make(level, seed)
        self.patrol = Random(self.config.seed+self.level)
        excluded = {*self.maze.corners, self.maze.center}
        self.gums = set(self.maze.cells - excluded)
        self.supers = set(self.maze.corners)
        self.time, self.deadline = 0.0, float(level.seconds)
        self.power_until = 0.0
        self.natural_power_until = 0.0
        if self.frozen_remaining is not None:
            self.frozen_remaining = float(level.seconds)
        self.marked: tuple[Mark, ...] = ()
        self.started = False
        self.distance_origin: Cell | None = None
        self.distances: dict[Cell, int] = {}
        self.routes: dict[Cell, dict[Cell, int]] = {}
        self.reset_actors()

    def reset_actors(self) -> None:
        """Return actors to spawn and grant a short safe recovery period."""
        self.player = Motion(self.maze.center)
        roster = ROSTERS.get(self.level+1) if not self.encounters else None
        self.difficulty = DIFFICULTY[self.level+1] if roster else DEFAULT
        self.enemies = [Enemy(corner) for corner in self.maze.corners]
        for slot, enemy in enumerate(self.enemies):
            if roster:
                enemy.profile = roster[slot]
                enemy.sight = cone(self.config, self.difficulty, enemy.profile)
            enemy.ready_at = self.time + 4 + slot * 1.2
        self.desired: Direction | None = None
        self.travel: Direction | None = None
        self.shield_until = self.time + 1.5

    def direction(self, direction: Direction) -> None:
        """Buffer a turn and start the stage on the first move input."""
        if self.phase is Phase.PLAY:
            self.desired = direction
            self.started = True

    def pause(self) -> None:
        """Toggle pause without advancing any simulation clock."""
        if self.phase in (Phase.PLAY, Phase.PAUSE):
            paused = self.phase is Phase.PAUSE
            self.phase = Phase.PLAY if paused else Phase.PAUSE

    @property
    def powered(self) -> bool:
        """Report whether enemies are currently edible."""
        return self.time < self.power_until

    def power_up(self, from_cheat: bool = False) -> None:
        """Apply player power and clear every pending or active attack."""
        self.power_until = self.time + self.config.power_seconds
        if not from_cheat:
            self.natural_power_until = self.power_until
        self.marked = ()
        for enemy in self.enemies:
            enemy.pending = None
            enemy.forget()
            enemy.ready_at = self.power_until + 2

    def toggle_cheat_mode(self) -> None:
        """Change access to cheat commands and clear effects on exit."""
        self.cheat_enabled = not self.cheat_enabled
        if not self.cheat_enabled:
            self.clear_cheats()

    def clear_cheats(self) -> None:
        """Restore normal behavior while retaining earned Super Gum time."""
        self.safe = self.freeze = self.fast = False
        if self.frozen_remaining is not None:
            self.toggle_timer_freeze()
        self.power_until = self.natural_power_until

    def toggle_timer_freeze(self) -> None:
        """Hold the remaining stage time while other clocks advance."""
        if self.frozen_remaining is None:
            self.frozen_remaining = max(0.0, self.deadline - self.time)
        else:
            self.deadline = self.time + self.frozen_remaining
            self.frozen_remaining = None

    def cheat(self, command: Cheat) -> str:
        """Apply one enabled review command and return its HUD feedback."""
        if not self.cheat_enabled or self.phase is not Phase.PLAY:
            return ""
        self.assisted = True
        if command is Cheat.SAFE:
            self.safe = not self.safe
            return f"Invincibility {'on' if self.safe else 'off'}"
        if command is Cheat.FREEZE:
            self.freeze = not self.freeze
            self.marked = ()
            for enemy in self.enemies:
                enemy.pending = None
            return f"Enemy freeze {'on' if self.freeze else 'off'}"
        if command is Cheat.SPEED:
            self.fast = not self.fast
            return f"Double speed {'on' if self.fast else 'off'}"
        if command is Cheat.LIFE:
            self.lives += 1
            return "Extra life added"
        if command is Cheat.POWER:
            self.power_up(from_cheat=True)
            return "Super Gum activated"
        if command is Cheat.SKIP:
            self.next_level()
            return "Level skipped"
        if command is Cheat.TIMER:
            self.toggle_timer_freeze()
            return ("Timer freeze on" if self.frozen_remaining is not None
                    else "Timer freeze off")
        if command is Cheat.RESTART:
            self.reset_level(reuse_maze=True)
            return "Level restarted"
        self.clear_cheats()
        return "Cheat effects cleared"

    def select_level(self, level: int) -> bool:
        """Jump to a valid stage, keeping the current score and lives."""
        if (not self.cheat_enabled or self.phase is not Phase.PLAY
                or not 0 <= level < len(self.config.levels)):
            return False
        self.assisted = True
        reuse_maze = level == self.level
        self.level = level
        self.reset_level(reuse_maze=reuse_maze)
        return True

    def next_level(self) -> None:
        """Keep score and lives and advance to the next stage or victory."""
        if self.level + 1 >= len(self.config.levels):
            self.phase = Phase.WIN
        else:
            self.level += 1
            self.reset_level()

    def lose_life(self, timed_out: bool = False) -> None:
        """Apply damage once and retain collected gums across a respawn."""
        self.lives -= 1
        if self.lives == 0:
            self.phase = Phase.LOSS
            return
        self.reset_actors()
        self.power_until = self.natural_power_until = self.time
        self.marked = ()
        if timed_out:
            self.deadline = self.time + self.config.levels[self.level].seconds

    def update(self, dt: float = STEP) -> None:
        """Run one fixed simulation tick, resolving contacts after power."""
        if self.phase is not Phase.PLAY or not self.started:
            return
        self.time += dt
        if (self.frozen_remaining is None
                and self.time + 1e-9 >= self.deadline):
            if self.safe:
                seconds = self.config.levels[self.level].seconds
                self.deadline = self.time + seconds
            else:
                self.lose_life(timed_out=True)
                return
        self.move_player(dt)
        if self.player.target is None:
            self.collect()
        if not self.gums:
            self.next_level()
            return
        if self.powered and self.player.cell != self.distance_origin:
            self.distance_origin = self.player.cell
            self.distances = self.maze.distances(self.player.cell)

        marks: list[Mark] = []
        policy = self.encounters[self.level] if self.encounters else None
        if policy and not self.powered:
            marks.extend(policy.marks(self.maze, self.time))
        for slot, enemy in enumerate(self.enemies):
            mark = self.move_enemy(slot, enemy, dt, policy)
            if mark is not None:
                marks.append(mark)
        self.marked = tuple(marks)
        self.resolve_contacts()

    def move_player(self, dt: float) -> None:
        """Choose the buffered legal turn, then finish any current edge."""
        if self.player.target is None:
            for direction in (self.desired, self.travel):
                if direction is not None:
                    target = self.maze.step(self.player.cell, direction)
                    if target != self.player.cell:
                        self.travel = direction
                        self.player.begin(target)
                        break
        self.player.advance(dt / (PLAYER_STEP * (0.5 if self.fast else 1)))

    def collect(self) -> None:
        """Consume the collectible under the player if one remains."""
        if self.player.cell in self.gums:
            self.gums.remove(self.player.cell)
            self.score += self.config.points_per_pacgum
        if self.player.cell in self.supers:
            self.supers.remove(self.player.cell)
            self.score += self.config.points_per_super_pacgum
            self.power_up()

    def move_enemy(self, slot: int, enemy: Enemy, dt: float,
                   policy: Encounter | None) -> Mark | None:
        """Resolve a respawn, special attack, or a wall-safe chase step."""
        if enemy.respawn_at:
            if self.time < enemy.respawn_at:
                return None
            enemy.respawn_at = 0
            enemy.body = Motion(enemy.home)
            enemy.forget()
            enemy.previous = None
            enemy.trail.clear()
            enemy.burst_ready = 0
            enemy.ready_at = self.time + 3
        if self.freeze:
            enemy.noticed = None
            if self.time >= enemy.expires:
                enemy.forget()
            return None
        body = enemy.body
        if enemy.pending is not None:
            return self.attack_tick(enemy, dt)
        self.detect(enemy)
        if body.target is None:
            if policy and not self.powered and self.time >= enemy.ready_at:
                plan = policy.attack(slot, self.maze, body.cell,
                                     self.player.cell)
                if plan is not None:
                    enemy.pending = plan
                    enemy.warning_until = self.time + plan.warning
                    enemy.attack_until = enemy.warning_until + plan.duration
                    enemy.charge_index = 0
                    return Mark(plan.cells, plan.mark, False)
            target = self.enemy_step(enemy)
            if target != body.cell:
                if enemy.profile != STANDARD:
                    enemy.trail.append(body.cell)
                    del enemy.trail[:-24]
                enemy.previous = body.cell
            body.begin(target)
        body.advance(dt*self.pace(enemy)/ENEMY_STEPS[slot])
        return None

    def pace(self, enemy: Enemy) -> float:
        """Keep frightened speed independent of pursuit bonuses."""
        if self.powered:
            return .8
        speed = self.difficulty.pace*enemy.profile.pace
        if enemy.mode == EnemyState.CHASE:
            speed *= 1.10
            if self.time < enemy.burst_until:
                speed *= enemy.profile.burst_factor
        return speed

    def detect(self, enemy: Enemy) -> None:
        """Acquire after continuous sight and retain only observations."""
        if self.powered:
            enemy.forget()
            enemy.mode = EnemyState.FRIGHTENED
            return
        body = enemy.body
        if enemy.seen is not None and self.time >= enemy.expires:
            enemy.forget()
        if not visible(self.maze, body.position, body.facing,
                       self.player.position, enemy.sight or self.config):
            enemy.noticed = None
            enemy.mode = (EnemyState.SEARCH if enemy.seen is not None
                          else EnemyState.WANDER)
            return
        if enemy.noticed is None:
            enemy.noticed = self.time
        delay = self.difficulty.reaction*enemy.profile.reaction
        if enemy.seen is None and self.time-enemy.noticed+1e-9 < delay:
            enemy.mode = EnemyState.WANDER
            return
        enemy.seen = tile(self.player.position)
        heading = self.player.facing if self.player.target else None
        enemy.goal = forecast(self.maze, body.cell, enemy.seen, heading,
                              enemy.profile.strategy, self.difficulty.horizon)
        enemy.expires = self.time+self.difficulty.memory*enemy.profile.memory
        enemy.mode = EnemyState.CHASE
        enemy.sweeping = False
        if (enemy.profile.strategy == Strategy.BURST and
                self.time >= enemy.burst_ready):
            enemy.burst_until = self.time+enemy.profile.burst_duration
            enemy.burst_ready = self.time+enemy.profile.burst_interval

    def routes_to(self, goal: Cell) -> dict[Cell, int]:
        """Reuse distance maps for both direct pursuit and local search."""
        if goal not in self.routes:
            if len(self.routes) >= 16:
                self.routes.clear()
            self.routes[goal] = self.maze.distances(goal)
        return self.routes[goal]

    def enemy_step(self, enemy: Enemy) -> Cell:
        """Route on legal edges, preferring forward travel on equal paths."""
        cell = enemy.body.cell
        options = self.maze.neighbors(cell)
        onward = [c for c in options if c != enemy.previous]
        if self.powered:
            return max(options, key=lambda c: (self.distances[c], c in onward))
        style = enemy.profile.strategy
        if enemy.mode == EnemyState.SEARCH and cell == enemy.goal:
            if style == Strategy.SWEEP:
                enemy.sweeping = True
            elif style in (Strategy.BURST, Strategy.SCOUT):
                enemy.forget()
        if enemy.seen is not None and not enemy.sweeping:
            goal = enemy.goal or enemy.seen
            if enemy.mode == EnemyState.CHASE and (
                    enemy.seen == cell or enemy.seen in options):
                goal = enemy.seen
            if cell == goal:
                return cell
            paths = self.routes_to(goal)
            if enemy.mode == EnemyState.SEARCH and enemy.trail:
                return min(options, key=lambda c: (
                    paths[c], c not in onward, enemy.trail.count(c)))
            return min(options, key=lambda c: (paths[c], c not in onward))

        choices = onward or list(options)
        if enemy.profile == STANDARD:
            return self.patrol.choice(choices)
        trail = enemy.trail
        ranked = patrol_exits(cell, choices, trail)
        if enemy.sweeping and enemy.seen is not None:
            distances = self.routes_to(enemy.seen)
            region = {c for c, d in distances.items() if d <= 3}
            step = frontier(self.maze, cell, ranked, trail, region)
            if step is not None:
                return step
            enemy.forget()

        if style == Strategy.SWEEP:
            straight = enemy.body.facing.from_cell(cell)
            if straight in ranked and straight not in trail:
                return straight
            if ranked[0] in trail:
                step = frontier(self.maze, cell, ranked, trail)
                if step is not None:
                    return step
            return ranked[0]
        if style == Strategy.SCOUT:
            return ranked[0]
        best = trail.count(ranked[0])
        ties = [c for c in ranked if trail.count(c) == best]
        return self.patrol.choice(ties)

    def attack_tick(self, enemy: Enemy, dt: float) -> Mark | None:
        """Advance a warned attack and traverse legal charge steps only."""
        plan = enemy.pending
        if plan is None:
            return None
        active = self.time >= enemy.warning_until
        body = enemy.body
        if self.time >= enemy.attack_until and body.target is None:
            enemy.pending = None
            enemy.ready_at = self.time + plan.cooldown
            return None
        if active and plan.charge:
            if body.target is None and enemy.charge_index < len(plan.charge):
                target = plan.charge[enemy.charge_index]
                if target in self.maze.neighbors(body.cell):
                    body.begin(target)
                enemy.charge_index += 1
            body.advance(dt / 0.082)
        return Mark(plan.cells, plan.mark, active and not plan.charge)

    def resolve_contacts(self) -> None:
        """Apply at most one hit per tick, or defeat touched edible foes."""
        row, col = self.player.position
        for enemy in self.enemies:
            if enemy.respawn_at:
                continue
            er, ec = enemy.body.position
            if hypot(row - er, col - ec) >= 0.34:
                continue
            if self.powered:
                self.score += self.config.points_per_ghost
                enemy.respawn_at = self.time + self.config.respawn_seconds
                enemy.pending = None
            elif not self.safe and self.time >= self.shield_until:
                self.lose_life()
                return
        if self.safe or self.powered or self.time < self.shield_until:
            return
        center = (round(row), round(col))
        if hypot(row - center[0], col - center[1]) <= 0.43:
            if any(mark.active and center in mark.cells
                   for mark in self.marked):
                self.lose_life()

    def enemy_state(self, enemy: Enemy) -> EnemyState:
        """Translate runtime timers into a presentation state."""
        if enemy.respawn_at:
            return EnemyState.RESPAWNING
        if self.powered:
            return EnemyState.FRIGHTENED
        if enemy.pending:
            if self.time < enemy.warning_until:
                return EnemyState.WARNING
            return EnemyState.ATTACK
        if enemy.mode is EnemyState.FRIGHTENED:
            return EnemyState.WANDER
        return enemy.mode

    def snapshot(self) -> Snapshot:
        """Copy all renderer-relevant state into immutable values."""
        actors = tuple(ActorView(*enemy.body.position, enemy.body.facing,
                                 self.enemy_state(enemy), enemy.sight)
                       for enemy in self.enemies)
        cheats = tuple(name for name, value in (
            ("SAFE", self.safe), ("FREEZE", self.freeze), ("FAST", self.fast)
        ) if value)
        return Snapshot(
            self.maze, ActorView(*self.player.position, self.player.facing),
            actors, frozenset(self.gums), frozenset(self.supers), self.marked,
            self.score, self.lives, self.level + 1, len(self.config.levels),
            (max(0, self.deadline - self.time)
             if self.frozen_remaining is None else self.frozen_remaining),
            max(0, self.power_until - self.time), self.time,
            self.time < self.shield_until, self.phase, self.started, cheats,
        )
