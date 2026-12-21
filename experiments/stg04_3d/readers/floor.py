"""The run's provenance, read beside the dumps (Paper II collection specification at e6313cc, §2
"Floor" and "Mass", tests 2 and 3; Dots' handoff of 2026-12-21 21:07 UTC, items 2 and 3; Dots'
review of 5a58605, items 1 and 2).

Floor: in patched mode every dump's reductions and the rebuild carry the threshold T1 froze,
taken only from the bytes of T1's completed stage B record with the patch accepted, and bound
to that record's SHA-256, its attempt and attempt manifest, its input identity and its build
binding. There is no default: a missing, malformed or inconsistent provenance is refused. Gas
is floor-affected where phi >= phi_c (inclusive) or a tracer carries the sticky flag. The
unpatched fallback must be selected explicitly; its record mode (plan section 6.2) is not
written yet, so it is refused rather than allowed to omit the patched quantities quietly.

Run: the production run's own identity (run id, the Enzo binary, the ICs), its explicit link to
the T1 record (that record's SHA-256 and attempt id; the production run id is not the T1 attempt
id) and its tracer normalization. Every dump carries the identity of the run that wrote it.

Tracer weight: plan section 6.3's count x mean tracer mass. Each tracer represents the run's
initial gas mass over the number of tracers seeded, a run constant; recovery is the linked count
times that weight against the AMR gas mass. A tracer's native particle mass is kept apart, as a
transport check only, never as its represented gas weight."""
import hashlib
import json
import math
import re
from dataclasses import asdict, dataclass

PATCHED, UNPATCHED = "patched", "unpatched"
SCHEMA = "stg04-3d-records-3"          # the output schema these records follow
_SHA = re.compile(r"^[0-9a-f]{64}$")
UNPATCHED_NOT_WRITTEN = ("the unpatched fallback's record mode (plan section 6.2) is not written yet; "
                         "it must be selected and approved explicitly, never by a missing threshold")


def digest(obj):
    """SHA-256 of an object's canonical JSON."""
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


CELLS_SCHEMA = "stg04-3d-cells-1"


def cells_digest(locators):
    """A component's cell membership as a versioned SHA-256 of its sorted canonical leaf
    locators, each (depth, i, j, k) on that depth's lattice of the original periodic grid. Only
    the format is shared: each reader computes the locators itself."""
    cells = sorted([int(x) for x in loc] for loc in locators)
    return digest({"schema": CELLS_SCHEMA, "cells": cells})


def _sha(name, v):
    if not (isinstance(v, str) and _SHA.match(v)):
        raise ValueError(f"{name} is not a SHA-256")


def _number(name, v, positive=True):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or (positive and v <= 0):
        raise ValueError(f"{name} {v!r} is not a finite positive number")


@dataclass(frozen=True)
class Floor:
    mode: str                  # PATCHED or UNPATCHED, chosen explicitly
    phi_c: float               # T1's frozen threshold (patched); None when unpatched
    t1_record_sha256: str      # the bytes of the stage B record phi_c was read from
    t1_attempt_id: str         # T1's attempt and its manifest's digest
    t1_attempt_sha256: str
    t1_inputs_sha256: str      # the stage's input identity (seed, CAMB build) and build binding
    t1_binding_sha256: str
    build_sha256: str          # the patched Enzo binary T1 accepted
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
        for name in ("t1_record_sha256", "t1_attempt_sha256", "t1_inputs_sha256", "t1_binding_sha256",
                     "build_sha256"):
            _sha(name, getattr(self, name))
        if not (isinstance(self.t1_attempt_id, str) and self.t1_attempt_id.strip()):
            raise ValueError("no T1 attempt id")
        if self.schema != SCHEMA:
            raise ValueError(f"records follow schema {SCHEMA}, not {self.schema}")
        return self

    def record(self):
        """The provenance as each path writes it, with its digest (key ("floor", 0))."""
        d = asdict(self)
        d["digest"] = digest(asdict(self))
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


def from_t1_bytes(raw, expected_sha256):
    """The provenance from the bytes of T1's stage B record (as t1/run.py writes it): parsed
    from the same bytes that are hashed. Refused unless the stage completed, the patch was
    accepted, the record carries its attempt, attempt-manifest digest, input identity and build
    binding with a patched binary, and the bytes have the expected SHA-256, the accepted
    record's digest from the frozen launch record (required: a mutually consistent but
    substituted record must not pass)."""
    _sha("the accepted T1 record's SHA-256", expected_sha256)
    sha = hashlib.sha256(raw).hexdigest()
    if sha != expected_sha256:
        raise ValueError("the T1 record's bytes are not the accepted record")
    rec = json.loads(raw)
    if rec.get("completed") is not True:
        raise ValueError("T1's stage B record is not complete")
    if rec.get("patch_accepted") is not True:
        raise ValueError("T1 did not accept the patch; the patched mode has no accepted threshold")
    if not isinstance(rec.get("inputs"), dict) or not isinstance(rec.get("binding"), dict):
        raise ValueError("the T1 record carries no input identity or build binding")
    build = rec["binding"].get("binaries", {}).get("patched")
    return require(Floor(PATCHED, rec.get("phi_c"), sha, rec.get("attempt_id"), rec.get("attempt_sha256"),
                         digest(rec["inputs"]), digest(rec["binding"]), build))


def from_t1(path, expected_sha256):
    with open(path, "rb") as f:
        return from_t1_bytes(f.read(), expected_sha256)


RUN_FIELDS = ("run_id", "build_sha256", "ic_sha256")


@dataclass(frozen=True)
class Run:
    run_id: str                  # the production run's own id
    build_sha256: str            # the Enzo binary that wrote its dumps
    ic_sha256: str               # its initial conditions
    t1_record_sha256: str        # the T1 record whose threshold it runs under
    t1_attempt_id: str
    initial_gas_mass: float      # Msun, from the ICs, for the tracer weight
    n_seeded: int                # tracers seeded at the start

    def check(self, floor=None):
        """Raises ValueError unless complete, and linked to `floor` when given: the same T1
        record and attempt, and the build T1 accepted."""
        if not (isinstance(self.run_id, str) and self.run_id.strip()):
            raise ValueError("no production run id")
        for name in ("build_sha256", "ic_sha256", "t1_record_sha256"):
            _sha(name, getattr(self, name))
        _number("initial_gas_mass", self.initial_gas_mass)
        if isinstance(self.n_seeded, bool) or not isinstance(self.n_seeded, int) or self.n_seeded <= 0:
            raise ValueError(f"n_seeded {self.n_seeded!r} is not a positive count")
        if floor is not None:
            if self.t1_record_sha256 != floor.t1_record_sha256 or self.t1_attempt_id != floor.t1_attempt_id:
                raise ValueError("the production run names another T1 record or attempt")
            if self.build_sha256 != floor.build_sha256:
                raise ValueError("the production run's binary is not the patched build T1 accepted")
            if self.run_id == floor.t1_attempt_id:
                raise ValueError("the production run id is T1's attempt id, not its own")
        return self

    def identity(self):
        """What every dump of this run carries (key ("run", 0) in each record set)."""
        return {k: getattr(self, k) for k in RUN_FIELDS}

    def weight(self):
        """Section 6.3's represented gas mass per tracer, Msun (key ("weight", 0))."""
        return {"initial_gas_mass": float(self.initial_gas_mass), "n_seeded": int(self.n_seeded),
                "weight": float(self.initial_gas_mass) / int(self.n_seeded), "units": "Msun"}


def run_from_manifest(raw):
    """The production run from its manifest's bytes (JSON with the Run fields)."""
    d = json.loads(raw)
    return Run(**{k: d.get(k) for k in Run.__dataclass_fields__})


def require_run(snap_run, run, floor):
    """A dump's own identity must be the run's, and the run linked to the floor's T1 record."""
    if run is None:
        raise ValueError("no production run identity")
    run.check(floor)
    if snap_run is None or {k: snap_run.get(k) for k in RUN_FIELDS} != run.identity():
        raise ValueError("the dump was not written by this run (run id, build or ICs differ)")
    return run


@dataclass(frozen=True)
class Launch:
    """The frozen launch record of a production run, written and approved before it starts and
    kept apart from the run's own files: the digests of the accepted T1 stage B record and of the
    run manifest (identity, T1 link, tracer normalization). It is the trust anchor; the two
    inputs are accepted only when their bytes have these digests."""
    t1_record_sha256: str
    run_manifest_sha256: str

    def check(self):
        _sha("t1_record_sha256", self.t1_record_sha256)
        _sha("run_manifest_sha256", self.run_manifest_sha256)
        return self


def launch_from_bytes(raw):
    d = json.loads(raw)
    return Launch(d.get("t1_record_sha256"), d.get("run_manifest_sha256")).check()


def load(launch, t1_record_bytes, run_manifest_bytes):
    """The floor provenance and the production run, each from its own bytes, accepted only under
    the launch record's digests and linked to each other: substituting both inputs together, or
    either alone, is refused."""
    launch = launch.check()
    fl = from_t1_bytes(t1_record_bytes, launch.t1_record_sha256)
    if hashlib.sha256(run_manifest_bytes).hexdigest() != launch.run_manifest_sha256:
        raise ValueError("the run manifest's bytes are not the launch record's")
    run = run_from_manifest(run_manifest_bytes).check(fl)
    return fl, run
