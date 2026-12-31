"""Visual-only animation clocks and bounded, time-based elemental emitters."""
from dataclasses import dataclass
from math import cos, floor, pi, sin
from random import Random

ELEMENTS = ("nature", "ice", "lava", "shadow")
HOP_FRAMES = 24
BREATH_FRAMES = 8
PARTICLE_LIMIT = 48


def hop(phase: float) -> float:
    """Return normalized height between takeoff and touchdown."""
    u = min(1., max(0., (phase-.19)/.57))
    return sin(pi*u)


def silhouette(phase: float) -> tuple[float, float, float]:
    """Return width, height and lateral wobble about the fixed sole."""
    press = sin(pi*min(1., phase/.19)) if phase < .19 else 0.
    spring = hop(phase)
    landing = max(0., 1-abs(phase-.81)/.07)
    settle = sin((phase-.76)*32)*max(0., 1-(phase-.76)/.24)
    return (1+.15*press-.085*spring+.15*landing,
            1-.20*press+.16*spring-.23*landing,
            .025*settle if phase > .76 else 0.)


@dataclass(frozen=True)
class Emission:
    """One world-anchored particle with velocities in cells per second."""

    effect: str
    time: float
    life: float
    row: float
    col: float
    dx: float
    dy: float
    lift: float
    gravity: float
    rise: float


# effect, emissions/second, lifetime, horizontal spread, rise, gravity.
AMBIENT = {
    "nature": (("mote", 3., .78, .10, .20, 0.),),
    "ice": (("frost", 3., .56, .15, .18, 0.),
            ("crystal", 1.5, .38, .05, .09, 0.)),
    "lava": (("ember", 6., .66, .15, .36, -.12),
             ("spark", 1.7, .35, .23, .49, -.3)),
    "shadow": (("smoke", 4., .72, .12, .18, 0.),
               ("energy", 2.3, .56, .21, .25, 0.),
               ("wisp", 4., .50, .09, .04, 0.)),
}


class Particles:
    """Schedule emissions by elapsed time and interpolate emitter positions."""

    def __init__(self, disabled: set[str]) -> None:
        """Start an empty world-local pool."""
        self.disabled = disabled
        self.items: list[Emission] = []
        self.last: dict[int, tuple[float, float, float, float]] = {}

    def emit(self, element: str, effect: str, seed: int, at: float,
             row: float, col: float, life: float, spread: float, rise: float,
             gravity: float, ground: bool = False) -> None:
        """Spawn one repeatable particle inside the shared count budget."""
        key = element+"_"+effect
        if key in self.disabled or len(self.items) >= PARTICLE_LIMIT:
            return
        rng = Random(seed)
        self.items.append(Emission(
            key, at, life, row+rng.uniform(-.06, .06),
            col+rng.uniform(-.14, .14), rng.uniform(-spread, spread),
            rng.uniform(-.05, .05), .025 if ground else rng.uniform(.12, .33),
            gravity, rise))

    def advance(self, slot: int, element: str, t: float, row: float,
                col: float,
                phase: float, moving: bool) -> None:
        """Emit at fixed timestamps and detect the jump's landing phase."""
        prev = self.last.get(slot)
        self.last[slot] = (t, row, col, phase)
        if prev is None:
            return
        before, old_r, old_c, old_phase = prev
        dt = t-before
        if dt <= 0 or dt > .5 or abs(old_r-row)+abs(old_c-col) > 1.6:
            return
        for j, (kind, rate, life, spread, rise, grav) in enumerate(
                AMBIENT[element]):
            if kind == "wisp" and not moving:
                continue
            shift = (slot*.31+j*.27) % 1
            for n in range(floor(before*rate+shift)+1, floor(t*rate+shift)+1):
                at = (n-shift)/rate
                f = (at-before)/dt
                self.emit(element, kind, slot*1789+j*273+n, at,
                          old_r+(row-old_r)*f, old_c+(col-old_c)*f,
                          life, spread, rise, grav)
        progress = (phase-old_phase) % 1
        landing = (.76-old_phase) % 1
        if moving and 0 < landing <= progress < .9 and element in (
                "nature", "ice"):
            f = landing/progress
            for n in range(3):
                ice = element == "ice"
                self.emit(element, "mist" if ice else "droplet",
                          int((before+dt*f)*100)+n, before+dt*f,
                          old_r+(row-old_r)*f, old_c+(col-old_c)*f,
                          .40, .49, .09 if ice else .65,
                          0. if ice else -2.7, True)

    def expire(self, t: float) -> None:
        """Retire expired sprites before processing another frame."""
        self.items = [p for p in self.items if 0 <= t-p.time < p.life]

    def samples(self, t: float) -> list[tuple[str, float, float, float]]:
        """Return quantized fade sprites with current ground point and lift."""
        result = []
        for p in self.items:
            age = t-p.time
            fade = min(5, int(6*age/p.life))
            z = max(0., p.lift+p.rise*age+.5*p.gravity*age**2)
            result.append((p.effect+str(fade), p.row+p.dy*age,
                           p.col+p.dx*age, z))
        return result


def breathe(t: float, slot: int) -> int:
    """Select a smooth idle breathing phase with individual offsets."""
    return int((1-cos(t*3.2+slot))*.499*(BREATH_FRAMES-1)+.5)
