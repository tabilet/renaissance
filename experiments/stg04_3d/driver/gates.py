"""Disk gates and the deletion gate (plan sections 2 and 3; Dots, 0054989 item 3).

Sizes passed to the gates are the sizes the run will write. For the main run they are T2's
measured sizes x 8 x 1.25 (main_run_gb); T2 and T2b use their own measured or planned sizes.
Free space is always measured on the volume, never credited from estimates.
"""
import re
from dataclasses import dataclass

MARGIN_GB = 20.0
SIZE_FACTOR = 8 * 1.25        # T2's measured sizes x 8 x 1.25
RETAINED_KINDS = ("transition", "kept", "check")
ROLES = ("main", "T2", "T2b")


def main_run_gb(t2_measured_gb):
    return SIZE_FACTOR * float(t2_measured_gb)


@dataclass(frozen=True)
class Sizes:
    """GB per item as the run will write it."""
    transient: float
    retained: float               # a transition, kept or check dump
    records: float = 0.0          # one dump's reducer and reference records together
    digests: float = 0.0          # one dump's write-time digests and SHA-256 sums


def reserved(saves, start, sizes, deletion_permitted, check_times=()):
    """Space to reserve now for products of saves[start:] not yet written: every retained dump
    (transition, kept and check dumps), every dump's records and digests, and, when the
    deletion gate cannot release transient dumps, every transient dump too (plan section 2:
    they are then kept)."""
    rest = saves[start:]
    retained = [s for s in rest if s.kind in ("transition", "kept") or
                (s.kind == "transient" and s.t_myr in check_times)]
    transients = [s for s in rest if s.kind == "transient" and s.t_myr not in check_times]
    out = sizes.retained * len(retained) + (sizes.records + sizes.digests) * len(rest)
    if not deletion_permitted:
        out += sizes.transient * len(transients)
    return out


def launch_requirement(saves, sizes, deletion_permitted, check_times=(), stops=None):
    """The whole run's peak: everything reserved, plus two transient dumps at once when the
    gate can release them (the at-most-two rule), plus the StopCPUTime stops' dumps
    (stop_reserve), plus 20 GB."""
    n_tr = sum(1 for s in saves if s.kind == "transient" and s.t_myr not in check_times)
    extra = sizes.transient * min(2, n_tr) if deletion_permitted else 0.0
    return (reserved(saves, 0, sizes, deletion_permitted, check_times) + extra
            + stop_reserve(sizes, stops, deletion_permitted) + MARGIN_GB)


def launch_gate(saves, sizes, free_gb, deletion_permitted, check_times=(), stops=None):
    """Before launch: every scheduled write still to come, with space reserved for every
    retained product for the whole run, plus 20 GB, against measured free space (which already
    holds any held or partial file, such as T2's check dumps). Returns (ok, needed_gb)."""
    need = launch_requirement(saves, sizes, deletion_permitted, check_times, stops)
    return free_gb >= need, need


def write_gate(next_write_gb, reserved_unwritten_gb, free_gb):
    """Before each write: the next write, plus space still reserved for retained products not
    yet written, plus 20 GB."""
    need = next_write_gb + reserved_unwritten_gb + MARGIN_GB
    return free_gb >= need, need


@dataclass(frozen=True)
class Waiver:
    """Peter's written waiver: valid only if it names deletion of the main run's unique
    transient dumps and states that V1's data sufficiency is unverified. It defers V1 only."""
    names_deletion_of_unique_transients: bool
    states_v1_unverified: bool

    @property
    def valid(self):
        return self.names_deletion_of_unique_transients is True and self.states_v1_unverified is True


_SHA = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class T2Evidence:
    """Affirmative evidence that T2 passed: both results explicitly True and the SHA-256 of
    the T2 record that shows them. Anything else (None, a missing hash, a truthy non-bool)
    is no evidence, and the deletion gate holds."""
    full_cadence_passed: bool
    replay_passed: bool
    record_sha256: str

    @property
    def complete(self):
        return self.full_cadence_passed is True and isinstance(self.record_sha256, str) and \
            bool(_SHA.match(self.record_sha256))

    @property
    def both(self):
        return self.complete and self.replay_passed is True


def deletion_allowed(kind, verified, records_agree, role="main", evidence=None, waiver=None):
    """Retained files are never deleted. Otherwise (a) verified and records agree, and, for
    the main run only, (b) affirmative T2 evidence of the full-cadence check and the replay
    gate, or a valid waiver (which defers V1; P1 still needs the full-cadence pass,
    p1_scorable). T2 and T2b delete ordinary transient
    dumps under (a) alone; their check dumps are retained (T2's own retention policy).
    Returns (allowed, reason)."""
    if role not in ROLES:
        raise ValueError(f"unknown role {role!r}")
    if kind in RETAINED_KINDS:
        return False, f"{kind} dump is retained"
    if not (verified is True and records_agree is True):
        return False, "not verified or records disagree"
    if role != "main":
        return True, f"{role}: ordinary transient, verified and agreeing"
    if isinstance(evidence, T2Evidence) and evidence.both:
        return True, "T2 checks passed, on recorded evidence"
    if waiver is not None and waiver.valid:
        return True, "Peter's waiver (V1 deferred)"
    return False, "deletion gate holds: no affirmative T2 evidence and no valid waiver"


def deletion_permitted(role, evidence=None, waiver=None):
    """Whether the gate can release main-run transients at all, for the disk reservation."""
    return deletion_allowed("transient", True, True, role, evidence, waiver)[0]


def p1_scorable(evidence):
    """P1 is scored only if T2's full-cadence check passed; a waiver never enables it."""
    return isinstance(evidence, T2Evidence) and evidence.complete


def deletion_confirmed(path_exists, free_before_gb, free_after_gb, allocated_gb, rel=1e-9):
    """Plan section 2: the files are gone and free space on the same volume has risen by their
    full allocation, measured afresh (Dots, b31a858 item 2: no absolute allowance, so a small
    allocation cannot be confirmed with nothing released). rel absorbs float rounding only."""
    freed = free_after_gb - free_before_gb
    return (not path_exists) and allocated_gb > 0 and freed >= allocated_gb * (1 - rel)


@dataclass(frozen=True)
class StopPlan:
    """StopCPUTime stops the run takes (Dots' fourth to sixth reviews, item 2/3): n_stops, the
    CPU-time dumps one stop can write (enzo_output.max_cpu_dumps on the cycle-time bounds), and
    whether the generation held at the first stop is already on the volume at launch (then
    measured free space already holds it)."""
    n_stops: int
    cpu_dumps: int
    first_held_on_disk: bool = True


NO_STOPS = StopPlan(0, 0)     # the explicit plan for a run with no StopCPUTime stops


def stop_reserve(sizes, stops, deletion_permitted):
    """Space for the dumps that StopCPUTime stops add, composed on top of the scheduled saves'
    reservation. Every such dump is reserved at the frozen transient size (T2's measured sizes
    x 8 x 1.25 for the main run, main_run_gb), never at the latest dump's measured size, which
    can underestimate the next dump as refinement grows. Coincident redshift dumps are scheduled
    saves and are already reserved by reserved() and the at-most-two rule, so they are not
    counted again. With deletion permitted the peak is one stop at a time: its CPU-time dumps
    plus the previous generation, held until the new one verifies (not counted at the first stop
    when that generation is already on the volume). Without deletion every stop's dumps are
    kept."""
    if stops is None:
        return 0.0
    for x in (stops.n_stops, stops.cpu_dumps):
        if not (isinstance(x, int) and x >= 0):
            raise ValueError("counts must be non-negative integers")
    if stops.n_stops == 0:
        return 0.0
    if not deletion_permitted:
        return sizes.transient * stops.n_stops * stops.cpu_dumps
    held = 1 if (stops.n_stops >= 2 or not stops.first_held_on_disk) else 0
    return sizes.transient * (stops.cpu_dumps + held)
