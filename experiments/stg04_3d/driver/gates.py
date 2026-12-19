"""Disk gates and the deletion gate (plan sections 2 and 3)."""
from dataclasses import dataclass

MARGIN_GB = 20.0
SIZE_FACTOR = 8 * 1.25        # T2's measured sizes x 8 x 1.25
RETAINED_KINDS = ("transition", "kept", "check")


def launch_gate(write_sizes_t2_gb, retained_t2_gb, free_gb):
    """Before launch: every scheduled write (T2's measured sizes x 8 x 1.25), space reserved
    for every retained file for the whole run, plus 20 GB. Returns (ok, needed_gb)."""
    need = SIZE_FACTOR * (sum(write_sizes_t2_gb) + sum(retained_t2_gb)) + MARGIN_GB
    return free_gb >= need, need


def write_gate(next_write_gb, reserved_unwritten_gb, free_gb):
    """Before each write: the next write, plus space still reserved for retained files not
    yet written, plus 20 GB."""
    need = next_write_gb + reserved_unwritten_gb + MARGIN_GB
    return free_gb >= need, need


@dataclass(frozen=True)
class Waiver:
    """Peter's written waiver: valid only if it names deletion of the main run's unique
    transient dumps and states that V1's data sufficiency is unverified."""
    names_deletion_of_unique_transients: bool
    states_v1_unverified: bool

    @property
    def valid(self):
        return self.names_deletion_of_unique_transients and self.states_v1_unverified


def deletion_allowed(kind, verified, records_agree, t2_full_cadence_passed, replay_passed,
                     waiver=None):
    """(a) verified and records agree, and (b) T2's full-cadence check and replay gate passed,
    or a valid waiver. Retained files are never deleted."""
    if kind in RETAINED_KINDS:
        return False, f"{kind} dump is retained"
    if not (verified and records_agree):
        return False, "not verified or records disagree"
    if t2_full_cadence_passed and replay_passed:
        return True, "T2 checks passed"
    if waiver is not None and waiver.valid:
        return True, "Peter's waiver"
    return False, "deletion gate holds: no T2 pass and no valid waiver"
