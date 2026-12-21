"""The floor's run-level provenance (Paper II collection specification at e6313cc, §2 "Floor" and
test 2; Dots' 2026-12-21 21:07 UTC handoff, item 2; Gemini's first review, finding 3).

In patched mode every dump's reductions and the rebuild carry the threshold T1 froze, bound to
the T1 record it came from, the attempt, the build and the output schema. There is no default:
a missing, malformed or inconsistent provenance is refused, never replaced. Gas is floor-affected
where phi >= phi_c (inclusive) or a tracer carries the sticky flag. The unpatched fallback must
be selected explicitly; its record mode (plan section 6.2's conservative history rule) is not
written yet, so both paths refuse it rather than omit the patched quantities quietly."""
import hashlib
import json
import math
import re
from dataclasses import asdict, dataclass

PATCHED, UNPATCHED = "patched", "unpatched"
SCHEMA = "stg04-3d-records-2"          # the output schema these records follow
_SHA = re.compile(r"^[0-9a-f]{64}$")
UNPATCHED_NOT_WRITTEN = ("the unpatched fallback's record mode (plan section 6.2) is not written yet; "
                         "it must be selected and approved explicitly, never by a missing threshold")


@dataclass(frozen=True)
class Floor:
    mode: str                  # PATCHED or UNPATCHED, chosen explicitly
    phi_c: float               # T1's frozen threshold (patched); None when unpatched
    t1_record_sha256: str      # the stage record phi_c was read from
    attempt_id: str            # the T1 attempt the threshold belongs to
    build_sha256: str          # the patched Enzo binary that wrote the dumps
    schema: str = SCHEMA

    def check(self):
        """Raises ValueError unless this is a complete, consistent provenance."""
        if self.mode == UNPATCHED:
            if self.phi_c is not None:
                raise ValueError("the unpatched mode has no floor threshold")
            raise ValueError(UNPATCHED_NOT_WRITTEN)
        if self.mode != PATCHED:
            raise ValueError(f"floor mode {self.mode!r} is neither patched nor unpatched")
        if isinstance(self.phi_c, bool) or not isinstance(self.phi_c, (int, float)) \
                or not math.isfinite(self.phi_c) or not 0.0 < self.phi_c < 1.0:
            raise ValueError(f"phi_c {self.phi_c!r} is not a threshold between 0 and 1")
        for name in ("t1_record_sha256", "build_sha256"):
            if not (isinstance(getattr(self, name), str) and _SHA.match(getattr(self, name))):
                raise ValueError(f"{name} is not a SHA-256")
        if not (isinstance(self.attempt_id, str) and self.attempt_id.strip()):
            raise ValueError("no T1 attempt id")
        if self.schema != SCHEMA:
            raise ValueError(f"records follow schema {SCHEMA}, not {self.schema}")
        return self

    def record(self):
        """The provenance as each path writes it, with its digest (key ("floor", 0))."""
        d = asdict(self)
        d["digest"] = hashlib.sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()
        return d


def require(floor):
    """The provenance a reduction runs under: present and complete, else ValueError."""
    if floor is None:
        raise ValueError("no floor provenance: phi_c must come from T1's frozen record, never a default")
    if not isinstance(floor, Floor):
        raise ValueError("the floor provenance is not a Floor")
    return floor.check()


def affected(phi, flag, phi_c):
    """A tracer's gas is floor-affected at phi >= phi_c (inclusive) or with the sticky flag;
    a level or a refinement flag alone says nothing about the floor."""
    return bool(flag) or (math.isfinite(float(phi)) and float(phi) >= phi_c)


def from_t1(stage_b_record, stage_b_bytes_sha256):
    """The provenance from T1's completed stage B record, read from bytes whose SHA-256 is
    given: its frozen phi_c, its attempt id and the patched Enzo binary it bound. Refused unless
    the stage completed and the patch was accepted (the accepted T1 result)."""
    rec = stage_b_record
    if rec.get("completed") is not True:
        raise ValueError("T1's stage B record is not complete")
    if rec.get("patch_accepted") is not True:
        raise ValueError("T1 did not accept the patch; the patched mode has no accepted threshold")
    build = (rec.get("binding") or {}).get("binaries", {}).get("patched")
    return require(Floor(PATCHED, rec.get("phi_c"), stage_b_bytes_sha256, rec.get("attempt_id"), build))
