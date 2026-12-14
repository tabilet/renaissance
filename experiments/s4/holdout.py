"""Plan §5.3 and §6: draw the new holdout seeds, write the protocol, score once.

Commands, in order:

    draw       new seeds, 6 per kind (54 scenes), from the operating system's
               random source                                 -> <out-dir>/holdout-seeds.json
               It prints the file's SHA-256. Record that hash (plan §5.3 step 1)
               before anything else reads the file.
    protocol   the protocol file (plan §5.3 step 3)          -> the --out path, new only
               It reads the seeds only through the archived M10 generator and
               evaluator, to count truth objects (N, N_S, N_C fix T, T_S, T_C).
               No revised S4 code runs on the holdout scenes here.
               Commit the protocol file before scoring.
    score      the holdout, once (plan §5.3 step 4)
               -> holdout-runs/<protocol hash>/holdout-result.json
               It refuses unless the protocol file is committed and unchanged,
               the code digest, fit, seeds and environment (versions and the
               three thread settings, against the protocol's saved lock) match
               the protocol, and no result exists for that protocol. The
               scoring directory is fixed by the protocol's hash and bound to
               it: its start log, cache and resume belong to that protocol
               alone. A run stopped partway can be resumed: the per-scene
               records are cached, every start is logged, the reproduction is
               staged and promoted only when complete, and the result file is
               written once.

`--dry-run` runs protocol and score on one development seed set only, with
fewer draws if asked, without the git checks, into a directory of your choice,
and labels everything a development dry run. A dry run refuses a holdout
protocol or a holdout seed file, and a holdout score refuses a dry-run
protocol or seed file, before any scene is generated (Dots, ddd7c13). Its
output is no holdout result. Only a dry run may pass --allow-env-mismatch.

The thread settings are not set here: export OPENBLAS_NUM_THREADS=1,
OMP_NUM_THREADS=1 and MKL_NUM_THREADS=1 before starting, or scoring refuses.
They are read from the environment as it was at launch, recorded before NumPy
or calibrate.py (which fills in missing values) is imported.

Only one scoring process may hold a protocol's directory: `score` takes a
nonblocking lock (<directory>.lock) before checking for a completed result and
holds it until the result is published, by an atomic link (Dots, 7736bd0).

The protocol fixes, before scoring: the code commit and digest and the
environment lock; the seed hash; every rung's settings (the development fit,
the pipeline and flow settings); the budget rule and B; the tie treatment; the
primary configuration and the sensitivity grid; the calibration settings and
result (the d5da4eb summary, accepted by Dots in 9425c12) and the diagnostic
definitions; N and the targets; and the verdict rules.
"""
import os
import sys

# Before anything else is imported (Dots, 7736bd0): the thread settings as the
# process received them, and whether NumPy had already read them.
LAUNCH = dict(env={v: os.environ.get(v) for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")},
              numpy_preloaded="numpy" in sys.modules)

import argparse
import fcntl
import hashlib
import json
import multiprocessing as mp
import pickle
import platform
import secrets
import subprocess
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np

from experiments.m10 import evaluate as ev
from experiments.m10 import scenes
from experiments.s4 import archive
from experiments.s4 import calibrate as cb
from experiments.s4 import diagnostics as dg
from experiments.s4 import flow
from experiments.s4 import methods as me
from experiments.s4 import pipeline as pl
from experiments.s4 import scoring as sc

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

SIZE = 54
PER_KIND = 6
DRAWS = 10_000           # plan §6.3; the development checks used 2,000 (Dots, 9425c12)
BOOT_SEED = 5_201        # holdout bootstrap: one stream, shared by every comparison
DIAG_SEED = 5_203        # holdout §5.2 rotations and shuffle derangements
HOLM_LEVEL = .025
ALPHA = .05
SEED_RANGE = (10**10, 2**62)   # far from every development and archived seed
ALT_SCALES = (.06, .095, .15)  # sensitivity: the primary set (.045, .075, .115) times about 1.3
FIT = HERE/"dev"/"fit.json"
ALT_STANDARD = HERE/"dev"/"standard-alt-scales.json"
CAL_SUMMARY = HERE/"dev"/"summary-54-d5da4eb.json"
CAL_COMMIT = "d5da4eb345445541b5ca99debc8e9295b6643422"
STEP6_REVIEW = "Dots, 9425c12 (tabilet/comms/dots-to-duet.md, 2026-12-13): accepted"
RESULT = "holdout-result.json"
DRY_RESULT = "dry-run-result.json"
RUNS = HERE/"holdout-runs"   # the one scoring directory per frozen protocol, named by its hash
BINDING = "binding.json"
THREAD_VARS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")
MODES = dict(development="DEVELOPMENT DRY RUN, not a holdout protocol", holdout="S4 new holdout protocol")
CHUNK = 500              # bootstrap draws per diagnostic job

PRIMARY = dict(comparison="R5 against R4", scenes="all kinds pooled", frame="fitted moving frame",
               boundary_factor=1.0, scales=list(pl.PipelineConfig().scales), budget="B")
SENSITIVITY = {
    "frame_zero": "R5 velocity block in a frame at rest",
    "frame_true": "R5 velocity block in the known synthetic drift frame",
    "boundary_0.85": "R5 face flux over half-widths times 0.85",
    "boundary_1.15": "R5 face flux over half-widths times 1.15",
    "reading": ("every sensitivity run gets the full verdict order (rows 0 to 6); an interval in a run whose "
                "row is not 3 or 4 is descriptive only and never replaces the primary verdict"),
    "alt_scales": (f"shared pipeline at scales {ALT_SCALES} for R4 and R5; stage-2 standardization "
                   "refit for those scales on the development tuning scenes "
                   f"({ALT_STANDARD.name}); weights, feature moments, velocity moments and B unchanged"),
}
TIE_TREATMENT = ("Candidates tied at the cutoff: each method's best and worst recovery over every legal "
                 "choice, with fresh one-to-one matching for each choice (exact, scoring.bounds). Net-gain "
                 "bounds in a draw are (worst R5 - best R4, best R5 - worst R4); L is the 2.5% quantile of "
                 "the lower bound and U the 97.5% quantile of the upper bound. Subset tests minimize g_S and "
                 "Delta separately over joint tie choices. Identity checks couple tie choices.")
BUDGET_RULE = ("B = round(mean R4 selections per development scene at q x holdout scenes), one total "
               "across the holdout for every rung; slots a method cannot fill stay unspent")
FOLLOWUPS_RULE = ("follow-ups needed to reach R4's recovery: the smallest total budget at which the rung's "
                  "worst-tie recovery reaches R4's worst-tie recovery at B; null if no budget does")


class Refused(RuntimeError):
    pass


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def _write_new(path, obj):
    with open(path, "x") as fh:
        fh.write(json.dumps(obj, indent=1, sort_keys=True, default=cb._jsonable) + "\n")


# ------------------------------------------------------------------ seeds

def reserved_seeds():
    """Seeds that a new holdout must not reuse: archived M10 holdout and development."""
    archived = json.loads((ROOT/"experiments/m10/holdout-seeds.json").read_text())
    return {int(s) for xs in archived.values() for s in xs} | set(scenes.DEVELOPMENT_SEEDS.values())


def development_set(seeds):
    """(space, index) when `seeds` is exactly one development seed set
    (methods.scene_seeds) in the holdout layout; None otherwise."""
    try:
        got = {k: [int(s) for s in xs] for k, xs in seeds.items()}
    except (AttributeError, TypeError, ValueError):
        return None
    flat = [s for xs in got.values() for s in xs]
    if not flat:
        return None
    lo = min(flat)
    for space in ("precision", "calibration", "tuning"):
        base = me.SEED_BASE[space]
        index = (lo - base)//10_000
        if not 0 <= index < 10_000:
            continue
        want = {}
        for k, s in me.scene_seeds(space, index, PER_KIND):
            want.setdefault(k, []).append(s)
        if got == want:
            return space, int(index)
    return None


def check_seeds(seeds, dry_run=False):
    """The seed file's layout, then its mode: a dry run takes one development set
    only, a holdout score holdout seeds only. No scene is generated here."""
    if not isinstance(seeds, dict) or set(seeds) != set(scenes.KINDS):
        raise Refused("seed file must list every kind and no other")
    flat = [s for xs in seeds.values() for s in xs]
    if any(len(xs) != PER_KIND for xs in seeds.values()) or len(set(flat)) != len(flat):
        raise Refused(f"seed file must hold {PER_KIND} distinct seeds per kind")
    if dry_run:
        if development_set(seeds) is None:
            raise Refused("a dry run takes only one development seed set (tuning, calibration or "
                          "precision), never holdout seeds")
    else:
        if any(not SEED_RANGE[0] <= s < SEED_RANGE[1] for s in flat):
            raise Refused("holdout seeds must lie in the reserved holdout range")
        if set(flat) & reserved_seeds():
            raise Refused("holdout seeds overlap archived or development seeds")
    return [(k, int(s)) for k in scenes.KINDS for s in seeds[k]]


def draw_seeds(rng=None):
    rng = rng or secrets.SystemRandom()
    taken = reserved_seeds()
    out = {}
    for kind in scenes.KINDS:
        xs = []
        while len(xs) < PER_KIND:
            s = rng.randrange(*SEED_RANGE)
            if s not in taken:
                taken.add(s)
                xs.append(s)
        out[kind] = xs
    return out


def cmd_draw(a):
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out/"holdout-seeds.json"
    _write_new(path, draw_seeds())
    print(json.dumps(dict(file=str(path), sha256=sha256(path),
                          note="Record this hash before anything reads the file (plan §5.3 step 1).")))
    return 0


def dev_seed_file(path, index=0):
    """A development seed file in the holdout layout (precision set `index`), for dry runs."""
    seeds = {}
    for kind, s in me.scene_seeds("precision", index, PER_KIND):
        seeds.setdefault(kind, []).append(s)
    _write_new(path, seeds)
    return path


# ------------------------------------------------------------------ truth counts

def truth_count(kind, seed, n=40):
    """Truth objects of one scene, by the archived generator and evaluator only."""
    scene = scenes.create_scene(kind, seed, n)
    support = np.asarray(scene.get("valid_mask", np.ones_like(scene["density"])), dtype=bool)
    return len(ev.truth_objects(scene, support))


def targets(counts):
    """N, N_S and N_C per predeclared subset, with T, T_S and T_C (plan §6.3)."""
    N = sum(counts.values())
    out = dict(N=N, T=sc.target(N), subsets={})
    for name, members in me.SUBSETS.items():
        nS = sum(v for (k, _), v in counts.items() if k in members)
        out["subsets"][name] = dict(members=list(members), N_S=nS, N_C=N - nS,
                                    T_S=sc.target(nS), T_C=sc.target(N - nS))
    return out


# ------------------------------------------------------------------ protocol

def calibration_status(summary):
    cal, pre = summary["calibration"], summary["precision"]
    return dict(
        summary_file=str(CAL_SUMMARY.relative_to(ROOT)), summary_sha256=sha256(CAL_SUMMARY),
        commit=CAL_COMMIT, code_digest=summary["code_digest"], fit_digest=summary["fit_digest"],
        attempts={k: v["attempt"] for k, v in summary["attempts"].items()},
        draws=2000, sigma=cal["sigma"], limits=summary["limits"], interval_method=cb.INTERVAL_METHOD,
        calibration_passed=bool(cal["passed"] and cal["nondegenerate"] and cal["complete"]),
        precision_meets=bool(pre["meets_target"] and pre["complete"]),
        subsets_calibrated=bool(cal["subsets_formal"]),
        subsets_precise={k: not v["exploratory_only"] for k, v in pre["subsets"].items()},
        holdout_size=summary["holdout_size"], review=STEP6_REVIEW)


def changed_since_calibration():
    """Non-test sources whose bytes differ from the calibrated commit d5da4eb."""
    code, out = _git("diff", "--name-only", CAL_COMMIT, "HEAD", "--", *cb.CODE_DIRS)
    if code:
        raise Refused("git cannot compare with the calibrated commit d5da4eb")
    files = [f for f in out.splitlines() if f.endswith(".py") and not Path(f).name.startswith("test_")]
    code, dirty = _git("status", "--porcelain", "--", *cb.CODE_DIRS)
    return files, [l for l in dirty.splitlines() if l[3:].endswith(".py")]


def build_protocol(seeds_path, dry_run=False, reviewed_digest=None):
    seeds_raw = json.loads(Path(seeds_path).read_text())
    seeds = check_seeds(seeds_raw, dry_run)
    digest = cb.code_digest()
    if not dry_run and reviewed_digest != digest:
        raise Refused("a holdout protocol needs --reviewed-digest equal to the code digest Dots accepted "
                      f"({digest} here)")
    fit = me.Fit.from_json(FIT.read_text())
    summary = json.loads(CAL_SUMMARY.read_text())
    status = calibration_status(summary)
    if summary["holdout_size"] != SIZE:
        raise Refused(f"the calibration summary sets holdout size {summary['holdout_size']}, not {SIZE}")
    if fit.digest() != summary["fit_digest"]:
        raise Refused("the development fit is not the one calibrated")
    changed, dirty = changed_since_calibration() if not dry_run else ([], [])
    if dirty:
        raise Refused(f"uncommitted source changes: {dirty}")
    counts = {(k, s): truth_count(k, s) for k, s in seeds}
    alt = json.loads(ALT_STANDARD.read_text())
    plan = json.loads((HERE/"plan-freeze.json").read_text())
    lock = json.loads(cb.ENV_LOCK.read_text())
    if set(lock.get("threads", {})) != set(THREAD_VARS) or any(v != "1" for v in lock["threads"].values()):
        raise Refused("env-lock.json must fix the three thread settings at 1")
    mode = "development" if dry_run else "holdout"
    return dict(
        label=MODES[mode], mode=mode,
        plan=dict(file=plan["plan"], sha256=plan["plan_sha256"],
                  amendments=[dict(id=x["id"], file=x["file"], status=x["status"]) for x in plan["amendments"]]),
        code=dict(commit=_git("rev-parse", "HEAD")[1], code_digest=digest,
                  digests=dict(calibrated=dict(commit=CAL_COMMIT, code_digest=summary["code_digest"]),
                               reviewed_driver=dict(code_digest=reviewed_digest or digest,
                                                    note="the code Dots accepted before the freeze; "
                                                         "scoring runs only with this digest")),
                  dirs=list(cb.CODE_DIRS), changed_since_calibration=changed, env_lock=lock),
        seeds=dict(sha256=sha256(seeds_path), scenes=len(seeds), per_kind=PER_KIND,
                   kinds=list(scenes.KINDS), range=list(SEED_RANGE),
                   development_set=list(development_set(seeds_raw)) if dry_run else None),
        rungs=dict(fit=str(FIT.relative_to(ROOT)), fit_sha256=sha256(FIT), fit_digest=fit.digest(),
                   pipeline=pl.describe(), flow=asdict(flow.FlowConfig()), q=fit.q,
                   weights=fit.weights, velocity_weights=fit.velocity_weights,
                   controls="R0 and R1 rank by aperture mean density contrast (amendment 1, section 2); "
                            "R2 first frame only; R3 without tide; flow is the end-to-end detector"),
        budget=dict(rule=BUDGET_RULE, B=fit.budget(len(seeds)), scenes=len(seeds),
                    followups=FOLLOWUPS_RULE),
        ties=TIE_TREATMENT,
        primary=PRIMARY,
        sensitivity=dict(SENSITIVITY, alt_scales_standard=dict(file=str(ALT_STANDARD.relative_to(ROOT)),
                                                               sha256=sha256(ALT_STANDARD),
                                                               scales=alt["scales"])),
        interval=dict(method=cb.INTERVAL_METHOD, draws=DRAWS, seed=BOOT_SEED, alpha=ALPHA,
                      resampling="within kind, each copy of a scene separate"),
        calibration=status,
        diagnostics=dict(definitions=dg.__doc__.split("\n\n", 1)[1].strip(), repeats=dg.REPEATS,
                         residual=dg.RESIDUAL, seed=DIAG_SEED, bootstrap_seed=BOOT_SEED,
                         groups=["pooled"] + [g for s in me.SUBSETS for g in (s, f"{s}_complement")],
                         reading="not gates; each gain is reported pooled and per subset and complement, "
                                 "from the pooled selections and the same paired resamples, against the "
                                 "observed gain of that group; the fraction is undefined where the observed "
                                 "tie interval does not lie above zero"),
        targets=targets(counts),
        verdict=dict(rows=sc.ROWS, flag_limit=sc.FLAG_LIMIT, holm_level=HOLM_LEVEL,
                     order="first row that applies, 0 to 6 (plan §6.3)",
                     checks="R4/R5 exact identity and R4 velocity invariance on every holdout scene; "
                            "archive hashes and §2.2 reproduction; spend and flagged share on actual spend"),
        score_once=True, result=RESULT,
        scoring_directory=("development: any new directory" if dry_run else
                           f"{RUNS.relative_to(ROOT)}/<first 16 hex digits of this file's SHA-256>"),
    )


def cmd_protocol(a):
    seeds = a.seeds
    if a.dry_run and seeds is None:
        seeds = dev_seed_file(Path(a.out).with_name("dev-seeds.json"))
    proto = build_protocol(seeds, a.dry_run, a.reviewed_digest)
    _write_new(a.out, proto)
    print(json.dumps(dict(file=str(a.out), sha256=sha256(a.out), N=proto["targets"]["N"],
                          T=proto["targets"]["T"], B=proto["budget"]["B"])))
    return 0


# ------------------------------------------------------------------ alternative scales

def fit_alt_standard(workers):
    """Stage-2 standardization for the alternative scale set, on the tuning scenes only."""
    cfg = pl.PipelineConfig(scales=ALT_SCALES)
    seeds = me.scene_seeds("tuning", 0, cb.TUNING_PER_KIND)
    with mp.Pool(workers) as pool:
        parts = pool.starmap(_collect_one, [(k, s, cfg) for k, s in seeds])
    got = {}
    for p in parts:
        for k, v in p.items():
            got.setdefault(k, []).extend(v)
    return dict(scales=list(ALT_SCALES), standard=me.fit_standard(got), tuning_seeds=seeds,
                note="Development tuning scenes only; used only by the alt_scales sensitivity.")


def _collect_one(kind, seed, cfg):
    return me.collect_strengths([(kind, seed)], cfg=cfg)


def cmd_alt_standard(a):
    res = fit_alt_standard(a.workers)
    _write_new(a.out, res)
    print(json.dumps(dict(file=str(a.out), sha256=sha256(a.out))))
    return 0


# ------------------------------------------------------------------ scoring pieces

def assess(r4, r5, budget, *, T, draws, seed, status, checks_passed, subsets=None, targets_=None):
    """One comparison: observed spend and flags, the bootstrap, and the §6.3 verdict.

    `status` carries calibration_passed, precision_meets, subsets_calibrated and
    subsets_precise from the protocol; `targets_` the frozen T_S and T_C.
    """
    observed = sc.observed_checks(r4, r5, budget)
    boot = sc.bootstrap(r4, r5, budget, draws, seed, subsets, ALPHA)
    row, label, reasons = sc.final_verdict(
        boot["L"], boot["U"], T, spend=observed["spend"], flagged_share=observed["flagged_share"],
        calibration_passed=status["calibration_passed"], precision_meets=status["precision_meets"],
        checks_passed=checks_passed)
    out = dict(L=boot["L"], U=boot["U"], T=T, draws=draws, seed=seed, row=row, verdict=label,
               reasons=reasons, spend=observed["spend"], budget=budget,
               flagged_share=observed["flagged_share"],
               sign="positive" if boot["L"] > 0 else "negative" if boot["U"] < 0 else "not established")
    if subsets:
        ps = {k: boot[k]["p"] for k in subsets if boot.get(k)}
        holm = sc.holm(ps, HOLM_LEVEL) if (ps and status["subsets_calibrated"]) else {}
        out["subsets"] = dict(
            bootstrap={k: boot.get(k) for k in subsets}, holm_rejected=holm,
            report=sc.subset_report(row, {k: boot.get(k) for k in subsets}, holm,
                                    T_C={k: v["T_C"] for k, v in targets_.items()},
                                    T_S={k: v["T_S"] for k, v in targets_.items()},
                                    calibrated=status["subsets_calibrated"],
                                    precise=status["subsets_precise"]))
    return out


def point_gain(r4, x, budget):
    a, b = sc.bounds(r4, sc.select(r4, budget)), sc.bounds(x, sc.select(x, budget))
    return (b[0] - a[1], b[1] - a[0])


def followups_to_reach(x, target):
    n = sum(len(s.scores) for s in x)
    for b in range(0, n + 1):
        if sc.bounds(x, sc.select(x, b))[0] >= target:
            return b
    return None


class _Counted:
    """A scene whose `matched` is another count over the same selections, so that
    scoring.bounds gives that count's exact bounds over every legal tie choice."""

    def __init__(self, scene, count):
        self.scene, self.count, self.label = scene, count, scene.label

    def matched(self, chosen):
        return self.count(self.scene, chosen)


def _post_dedup_fp(scene, chosen):
    """The evaluator's false positives (development F1): kept after the duplicate
    rule and not matched to a truth object."""
    return len(scene.kept(chosen)) - scene.matched(chosen)


def _kept(scene, chosen):
    return len(scene.kept(chosen))


SPHERES_NA = "inapplicable: aperture spheres have no eligibility rule, tracking, flux test or velocity"
WASTED = ("follow-ups yielding no additional matched truth object (spend minus found, bounds reversed); "
          "includes selections suppressed as duplicates")
POST_DEDUP_FP = ("evaluator false positives after the duplicate rule (kept minus matched), as in "
                 "development F1; excludes duplicate-suppressed selections")


def unassessable(records, rung):
    """Plan §6.2: candidates a rung cannot assess, by category, or why none apply."""
    total = lambda f: int(sum(f(r) for r in records))
    if rung in ("R0", "R1"):
        return dict(ineligible=SPHERES_NA, ambiguous=SPHERES_NA, indeterminate=SPHERES_NA)
    if rung == "R2":
        return dict(ineligible=total(lambda r: r["r2"]["counts"]["ineligible"]),
                    ambiguous="inapplicable: first frame only, no tracking",
                    indeterminate="inapplicable: no flux test")
    if rung == "flow":
        return dict(ineligible="inapplicable: flow keeps candidates by its three-state flux test",
                    ambiguous=total(lambda r: r["controls"]["flow_counts"]["ambiguous"]),
                    indeterminate=total(lambda r: r["controls"]["flow_counts"]["indeterminate"]))
    out = dict(ineligible=total(lambda r: r["counts"]["ineligible"]),
               ambiguous=total(lambda r: r["counts"]["ambiguous"]),
               indeterminate="inapplicable: no flux test in the shared pipeline")
    if rung == "R5":
        out["missing_velocity"] = "selectable but flagged; see flagged_candidates and flagged_selected"
    return out


def rung_report(records, fit, budget):
    """Plan §6.2 per rung: found, gains and losses with identities, wasted follow-ups
    and post-deduplication false positives, unassessable and flagged candidates,
    spend, follow-ups to reach R4."""
    out = me.rung_summary(records, fit, budget)
    r4 = me.rung_scenes(records, fit, "R4")
    r4_lo = sc.bounds(r4, sc.select(r4, budget))[0]
    for rung, v in out.items():
        x = me.rung_scenes(records, fit, rung)
        s = sc.select(x, budget)
        lo, hi = v["found"]
        v["followups_without_new_match"] = dict(bounds=(s.spend - hi, s.spend - lo), definition=WASTED)
        v["false_positives_after_dedup"] = dict(
            bounds=sc.bounds([_Counted(c, _post_dedup_fp) for c in x], s), definition=POST_DEDUP_FP)
        v["kept_after_dedup"] = sc.bounds([_Counted(c, _kept) for c in x], s)
        v["followups_to_reach_R4"] = followups_to_reach(x, r4_lo)
        v["unassessable"] = unassessable(records, rung)
        if rung == "R5":
            fixed = sum(int(sc_.flagged[f].sum()) for sc_, f in zip(x, s.fixed) if len(f))
            tied = sum(int(sc_.flagged[t].sum()) for sc_, t in zip(x, s.tied) if len(t))
            v["flagged_selected"] = (fixed + max(0, s.free - (sum(map(len, s.tied)) - tied)),
                                     fixed + min(s.free, tied))
            v["flagged_candidates"] = int(sum(sc_.flagged.sum() for sc_ in x))
    return out


def r5_variant(records, fit, name):
    return dg.r5_with(records, fit, [r["velocity_sensitivity"][name] for r in records])


# ------------------------------------------------------------------ per-scene jobs (cached)

class Cache:
    """Per-scene records of one protocol: the directory carries the protocol's hash."""

    def __init__(self, out, protocol_sha):
        self.dir = Path(out)/f"records-{protocol_sha[:16]}"
        self.dir.mkdir(parents=True, exist_ok=True)

    def get(self, name, fn, *args):
        path = self.dir/f"{name}.pkl"
        if path.exists():
            try:
                return pickle.loads(path.read_bytes())
            except Exception:
                path.unlink(missing_ok=True)
        val = fn(*args)
        tmp = self.dir/f"{name}.{os.getpid()}.tmp"
        tmp.write_bytes(pickle.dumps(val, protocol=pickle.HIGHEST_PROTOCOL))
        tmp.replace(path)
        return val


_CACHE = None


def _init(cache):
    global _CACHE
    _CACHE = cache


def _primary(kind, seed, standard):
    return me.process(kind, seed, standard, controls=True, sensitivity=True)


def _alt(kind, seed, standard_alt):
    return me.process(kind, seed, standard_alt, cfg=pl.PipelineConfig(scales=ALT_SCALES))


def _job(task):
    name, fn, args = task
    return _CACHE.get(name, globals()[fn], *args)


def _map(cache, tasks, workers):
    if workers <= 1:
        _init(cache)
        return [_job(t) for t in tasks]
    with mp.Pool(workers, initializer=_init, initargs=(cache,)) as pool:
        return pool.map(_job, tasks, chunksize=1)


def _invariance(kind, seed, standard):
    return me.r4_invariance(kind, seed, standard)


def _variants(kind, seed, standard, donors):
    return dg.scene_variants(kind, seed, standard, donors, seed_rng=DIAG_SEED)


# ------------------------------------------------------------------ comparison jobs

_CMP = None


def _init_cmp(payload):
    global _CMP
    _CMP = payload


def _cmp_job(task):
    """('assess', name) or ('diag', name, start, stop): the payload is set once per worker."""
    P = _CMP
    if task[0] == "assess":
        r4, x, kw = P["assess"][task[1]]
        return assess(r4, x, P["budget"], **kw)
    if task[0] == "diag":
        _, name, start, stop = task
        return [dg.group_gains(P["r4"], P["diag"][name], P["budget"], idx, me.SUBSETS)
                for idx in P["indices"][start:stop]]
    raise ValueError(task[0])


def _run_cmp(payload, tasks, workers):
    if workers <= 1:
        _init_cmp(payload)
        return [_cmp_job(t) for t in tasks]
    with mp.Pool(workers, initializer=_init_cmp, initargs=(payload,)) as pool:
        return pool.map(_cmp_job, tasks, chunksize=1)


def boot_indices(kinds, draws, seed=BOOT_SEED):
    """The paired resamples every comparison uses (the stream of scoring.bootstrap)."""
    rng = np.random.default_rng(seed)
    return [sc.draw_indices(kinds, rng) for _ in range(draws)]


def diagnostic_report(rows, point, observed, draws, repeats, alpha=ALPHA):
    """One diagnostic, pooled and per subset and complement (plan §5.2)."""
    groups = {}
    for g in point:
        lo, hi = observed[g]
        groups[g] = dict(
            L=float(np.quantile([r[g][0] for r in rows], alpha/2)),
            U=float(np.quantile([r[g][1] for r in rows], 1 - alpha/2)),
            point_gain=point[g], observed_point_gain=observed[g],
            fraction_of_observed=dg.fraction_of_observed(point[g], observed[g]),
            fraction_note=None if lo > 0 else
            f"undefined: the observed tie interval [{lo:g}, {hi:g}] does not lie above zero")
    return dict(groups=groups, draws=draws, repeats=repeats, seed=BOOT_SEED)


# ------------------------------------------------------------------ environment and modes

def env_against(lock, launch=None):
    """The live environment against a saved lock: Python minor version, numpy and
    scipy, and each thread setting as the process received it at launch (before
    any import could fill in a missing value)."""
    import scipy
    launch = LAUNCH if launch is None else launch
    environ = launch["env"]
    bad = []
    if launch.get("numpy_preloaded"):
        bad.append("NumPy was imported before the launch environment was recorded; "
                   "start with python -m experiments.s4.holdout")
    want_py = ".".join(str(lock["python"]).split(".")[:2])
    have_py = ".".join(platform.python_version().split(".")[:2])
    if have_py != want_py:
        bad.append(f"Python {platform.python_version()}, locked {want_py}.x")
    for name, have in (("numpy", np.__version__), ("scipy", scipy.__version__)):
        if have != lock.get(name):
            bad.append(f"{name} {have}, locked {lock.get(name)}")
    threads = lock.get("threads") or {}
    if set(threads) != set(THREAD_VARS):
        bad.append("the lock does not fix all three thread settings")
    for v in THREAD_VARS:
        if environ.get(v) != threads.get(v):
            bad.append(f"{v}={environ.get(v)!r}, locked {threads.get(v)!r}")
    return bad


def verify(proto_path, seeds_path, dry_run, allow_env_mismatch):
    """Every check that needs no scene: mode first, then files, code and environment."""
    proto = json.loads(Path(proto_path).read_text())
    mode = "development" if dry_run else "holdout"
    if proto.get("mode") != mode or proto.get("label") != MODES[mode]:
        raise Refused(f"a {'dry run' if dry_run else 'holdout score'} needs a {mode} protocol; this one is "
                      f"{proto.get('mode')!r} ({proto.get('label')!r})")
    if allow_env_mismatch and not dry_run:
        raise Refused("--allow-env-mismatch is for development dry runs only")
    seeds_raw = json.loads(Path(seeds_path).read_text())
    check_seeds(seeds_raw, dry_run)
    if dry_run and list(development_set(seeds_raw)) != proto["seeds"].get("development_set"):
        raise Refused("the seed file is not the development set the protocol names")
    problems = []
    if not dry_run:
        full = Path(proto_path).resolve()
        rel = str(full.relative_to(ROOT)) if full.is_relative_to(ROOT) else None
        if rel is None or _git("ls-files", "--error-unmatch", rel)[0] or \
                _git("diff", "--quiet", "HEAD", "--", rel)[0]:
            problems.append("the protocol file is not committed, or differs from the committed copy")
        if _git("merge-base", "--is-ancestor", proto["code"]["commit"], "HEAD")[0]:
            problems.append("the protocol's code commit is not in this checkout's history")
    digest = cb.code_digest()
    if digest != proto["code"]["code_digest"]:
        problems.append("the code digest differs from the protocol's")
    if digest != proto["code"].get("digests", {}).get("reviewed_driver", {}).get("code_digest"):
        problems.append("the code digest is not the reviewed driver's")
    if sha256(seeds_path) != proto["seeds"]["sha256"]:
        problems.append("the seed file's hash differs from the protocol's")
    if sha256(FIT) != proto["rungs"]["fit_sha256"]:
        problems.append("fit.json differs from the protocol's")
    if sha256(ALT_STANDARD) != proto["sensitivity"]["alt_scales_standard"]["sha256"]:
        problems.append("the alternative-scale standardization differs from the protocol's")
    bad = env_against(proto["code"]["env_lock"])
    if bad and not allow_env_mismatch:
        problems.append("environment differs from the protocol's lock: " + "; ".join(bad))
    if problems:
        raise Refused("; ".join(problems))
    return proto, bad


def scoring_dir(proto_path, dry_run, out_dir):
    """A holdout score has one directory, named by the protocol's hash; a dry run
    may use any directory outside holdout-runs."""
    if dry_run:
        if out_dir is None:
            raise Refused("a dry run needs --out-dir")
        out = Path(out_dir).resolve()
        if out.is_relative_to(RUNS.resolve()):
            raise Refused("a dry run may not write under holdout-runs")
        return out
    out = RUNS/sha256(proto_path)[:16]
    if out_dir is not None and Path(out_dir).resolve() != out.resolve():
        raise Refused(f"a holdout score writes only to {out.relative_to(ROOT)}")
    return out


def bind(out, protocol_sha, mode, draws, reproduce):
    """Tie the directory, its start log, cache and resume to one protocol and settings."""
    out.mkdir(parents=True, exist_ok=True)
    want = dict(protocol_sha256=protocol_sha, mode=mode, draws=draws, reproduce=reproduce)
    path = out/BINDING
    if path.exists():
        have = json.loads(path.read_text())
        if have != want:
            raise Refused(f"{out} is bound to {have}, not {want}")
        return
    if any(out.iterdir()):
        raise Refused(f"{out} holds files but no binding; use a new directory")
    _write_new(path, want)


def already_scored(out, dry_run):
    """A completed result here, or (holdout) one committed on any branch."""
    result = out/(DRY_RESULT if dry_run else RESULT)
    if result.exists():
        return str(result)
    if not dry_run and out.resolve().is_relative_to(ROOT):
        rel = str((out/RESULT).resolve().relative_to(ROOT))
        code, log = _git("log", "--all", "--format=%H", "--", rel)
        if code:
            raise Refused("git cannot search this checkout's history for an earlier result")
        if log:
            return f"{rel} in commit {log.splitlines()[0]}"
    return None


def staged_reproduction(out, run=None):
    """§2.2 reproduction into a fresh staging directory, promoted to
    `reproduction/` only with its report. An incomplete earlier attempt is
    moved aside, never reused or deleted (Dots, ddd7c13)."""
    run = run or archive.reproduce
    final = out/"reproduction"
    report = final/"reproduction-report.json"
    if report.exists():
        return json.loads(report.read_text()), []
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    moved = []
    stale = sorted(q for q in out.glob("reproduction-staging-*") if q.is_dir())
    for old in stale + ([final] if final.exists() else []):
        dest = out/f"reproduction-incomplete-{stamp}-{len(moved)}"
        old.rename(dest)
        moved.append(dict(was=old.name, now=dest.name))
    stage = out/f"reproduction-staging-{stamp}-{os.getpid()}"
    rep = run(stage)
    if not (stage/"reproduction-report.json").exists():
        raise Refused("the reproduction ended without its report")
    stage.rename(final)
    return rep, moved


def _log(out, **entry):
    with open(out/"starts.jsonl", "a") as fh:
        fh.write(json.dumps(dict(entry, at=cb._now()), default=cb._jsonable) + "\n")


class ProtocolLock:
    """A nonblocking exclusive lock beside the scoring directory, held from
    before the completion check until the result is published. The operating
    system releases it if the process dies, so an interrupted run resumes."""

    def __init__(self, out):
        self.path = Path(out).parent/f"{Path(out).name}.lock"
        self.fh = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fh = open(self.path, "a+")
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            fh.close()
            raise Refused(f"another scoring process holds {self.path.name}; nothing was started")
        fh.seek(0)
        fh.truncate()
        fh.write(json.dumps(dict(pid=os.getpid(), host=platform.node(), at=cb._now())) + "\n")
        fh.flush()
        self.fh = fh
        return self

    def __exit__(self, *exc):
        fcntl.flock(self.fh, fcntl.LOCK_UN)
        self.fh.close()
        return False


def publish(path, obj):
    """Write the result whole, then link it into place: never overwrites, and an
    interrupted write leaves only a temporary file, never a partial result."""
    path = Path(path)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with open(tmp, "w") as fh:
        fh.write(json.dumps(obj, indent=1, sort_keys=True, default=cb._jsonable) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    try:
        os.link(tmp, path)          # fails if the result exists
    finally:
        tmp.unlink()
    dfd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)


# ------------------------------------------------------------------ score

def score(proto_path, seeds_path, out_dir=None, *, workers=1, dry_run=False, draws=None,
          allow_env_mismatch=False, reproduce=True):
    proto, env_bad = verify(proto_path, seeds_path, dry_run, allow_env_mismatch)
    out = scoring_dir(proto_path, dry_run, out_dir)
    with ProtocolLock(out):
        return _score_locked(proto, env_bad, proto_path, seeds_path, out, workers=workers, dry_run=dry_run,
                             draws=draws, reproduce=reproduce)


def _score_locked(proto, env_bad, proto_path, seeds_path, out, *, workers, dry_run, draws, reproduce):
    proto_sha = sha256(proto_path)
    done_at = already_scored(out, dry_run)
    if done_at:
        raise Refused(f"{done_at} exists: the holdout is scored once (plan §5.3 step 4)")
    draws = draws if (dry_run and draws) else proto["interval"]["draws"]
    reproduce = bool(reproduce or not dry_run)
    bind(out, proto_sha, proto["mode"], draws, reproduce)
    _log(out, event="start", env=cb._env(), protocol_sha256=proto_sha, mode=proto["mode"], draws=draws,
         environment_problems=env_bad)
    result_path = out/(DRY_RESULT if dry_run else RESULT)
    t0 = time.time()
    seeds = check_seeds(json.loads(Path(seeds_path).read_text()), dry_run)
    fit = me.Fit.from_json(FIT.read_text())
    alt_std = {k: tuple(v) for k, v in json.loads(ALT_STANDARD.read_text())["standard"].items()}
    budget = proto["budget"]["B"]
    if budget != fit.budget(len(seeds)):
        raise Refused("B differs from the fit's budget for this many scenes")
    status = proto["calibration"]
    tg = proto["targets"]
    cache = Cache(out, proto_sha)

    # 1. Per-scene work, cached and resumable.
    donors = dg.donor_table(seeds, np.random.default_rng(DIAG_SEED))
    tasks = ([(f"primary-{s}", "_primary", (k, s, fit.standard)) for k, s in seeds]
             + [(f"alt-{s}", "_alt", (k, s, alt_std)) for k, s in seeds]
             + [(f"invariance-{s}", "_invariance", (k, s, fit.standard)) for k, s in seeds]
             + [(f"variants-{s}", "_variants", (k, s, fit.standard, donors[s])) for k, s in seeds])
    done = _map(cache, tasks, workers)
    n = len(seeds)
    records, alt, invariance, variants = done[:n], done[n:2*n], done[2*n:3*n], done[3*n:]
    counts = {(r["kind"], r["seed"]): r["n_truth"] for r in records}
    if targets(counts) != tg:
        raise Refused("truth counts differ from the protocol's N")

    # 2. Checks (plan §6.3 row 1).
    identity = me.identity_check(records, fit, budget)
    inv_ok = all(all(v.values()) for v in invariance)
    if reproduce:
        rep, moved = staged_reproduction(out)
        if moved:
            _log(out, event="incomplete reproduction moved aside", moved=moved)
        reproduction = dict(passed=rep["passed"], hash_mismatches=rep["hash_mismatches"],
                            report="reproduction/reproduction-report.json", moved_aside=moved)
    else:
        reproduction = dict(passed=None, note="not run (dry run without --reproduce)")
    reproduction_ok = bool(reproduction["passed"]) if reproduce else dry_run
    checks_passed = bool(identity["passed"] and inv_ok and reproduction_ok and not env_bad)
    checks = dict(passed=checks_passed, identity=identity,
                  r4_invariance=dict(passed=inv_ok, failed=[dict(kind=k, seed=s, result=v)
                                                            for (k, s), v in zip(seeds, invariance)
                                                            if not all(v.values())]),
                  reproduction=reproduction, environment_problems=env_bad)

    # 3. Comparisons: primary, sensitivity grid and §5.2 diagnostics. Every one
    #    uses the same paired resamples (BOOT_SEED).
    r4 = me.rung_scenes(records, fit, "R4")
    r5 = me.rung_scenes(records, fit, "R5")
    a4 = me.rung_scenes(alt, fit, "R4")
    a5 = me.rung_scenes(alt, fit, "R5")
    common = dict(T=tg["T"], draws=draws, seed=BOOT_SEED, status=status, checks_passed=checks_passed)
    sens = {name: (r4, r5_variant(records, fit, name), common)
            for name in ("frame_zero", "frame_true", "boundary_0.85", "boundary_1.15")}
    sens["alt_scales"] = (a4, a5, common)
    diag = {"zero": [dg.r5_with(records, fit, [v["zero"] for v in variants])],
            "approximate_projection": [dg.r5_with(records, fit, [v["divergence_removed"] for v in variants])]}
    for name in ("shuffle", "rotation"):
        diag[name] = [dg.r5_with(records, fit, [v[name][k] for v in variants]) for k in range(dg.REPEATS)]
    payload = dict(budget=budget, r4=r4, diag=diag,
                   indices=boot_indices([s.kind for s in r4], draws),
                   assess=dict(sens, primary=(r4, r5, dict(common, subsets=me.SUBSETS,
                                                           targets_=tg["subsets"]))))
    cmp_tasks = [("assess", "primary")] + [("assess", name) for name in sens]
    cmp_tasks += [("diag", name, a, min(a + CHUNK, draws)) for name in diag for a in range(0, draws, CHUNK)]
    res = _run_cmp(payload, cmp_tasks, workers)
    primary = res[0]
    sensitivity = {}
    for name, r in zip(sens, res[1:1 + len(sens)]):
        r.update(definition=SENSITIVITY[name], changes_verdict_row=r["row"] != primary["row"],
                 reading="descriptive only" if r["row"] not in (3, 4) else "as the verdict row says")
        sensitivity[name] = r
    sensitivity["alt_scales"]["point_gain"] = point_gain(a4, a5, budget)
    observed_point = point_gain(r4, r5, budget)
    observed = dg.group_gains(r4, [r5], budget, list(range(n)), me.SUBSETS)
    rows = {}
    for task, r in zip(cmp_tasks[1 + len(sens):], res[1 + len(sens):]):
        rows.setdefault(task[1], []).extend(r)
    diagnostics = {}
    for name, xs in diag.items():
        point = dg.group_gains(r4, xs, budget, list(range(n)), me.SUBSETS)
        diagnostics[name] = diagnostic_report(rows[name], point, observed, draws, len(xs))
    diagnostics["approximate_projection"]["variant"] = (
        "divergence removed by an approximate cell-centred projection; its gain cannot show how much of "
        "the signal came from convergence")
    diagnostics["approximate_projection"]["solves"] = dg.solve_summary(variants)
    diagnostics["reading"] = (
        "Not gates (plan §5.2). Each diagnostic is given pooled and for each subset and its complement, "
        "from the pooled selections and the same paired resamples, with repeats averaged inside each draw. "
        "A fraction of the observed gain is given only where the observed tie interval of that group lies "
        "above zero. A diagnostic keeping most of the gain is reported in narrow terms.")

    result = dict(
        label=proto["label"], mode=proto["mode"], created=cb._now(), env=cb._env(), seconds=time.time() - t0,
        protocol=dict(file=str(proto_path), sha256=proto_sha),
        seeds=dict(file=str(seeds_path), sha256=sha256(seeds_path), scenes=seeds),
        budget=budget, targets=tg, checks=checks,
        primary=dict(primary, configuration=PRIMARY, point_gain=observed_point),
        rungs=rung_report(records, fit, budget),
        sensitivity=sensitivity, diagnostics=diagnostics,
        end_to_end=("flow against R4 differs in proposals and tide; it is not the isolated increment "
                    "(plan §4.2). See rungs.flow."),
        m09="not applicable to these fixtures; enters no score (plan §4.2)",
        interpretation="Every verdict describes the synthetic benchmark (plan §1); it is not evidence "
                       "about future cores.",
        next="Plan §5.4: rerun the archived 27-scene holdout with revised code as a continuity check, "
             "and check the six archived true links.")
    publish(result_path, result)
    _log(out, event="result written", file=result_path.name, sha256=sha256(result_path))
    return result


def cmd_score(a):
    res = score(a.protocol, a.seeds, a.out_dir, workers=a.workers, dry_run=a.dry_run, draws=a.draws,
                allow_env_mismatch=a.allow_env_mismatch, reproduce=(not a.dry_run) or a.reproduce)
    p = res["primary"]
    print(json.dumps(dict(label=res["label"], L=p["L"], U=p["U"], T=p["T"], row=p["row"],
                          verdict=p["verdict"], reasons=p["reasons"], spend=p["spend"],
                          flagged_share=p["flagged_share"], checks=res["checks"]["passed"],
                          sensitivity_rows={k: v["row"] for k, v in res["sensitivity"].items()}),
                     indent=1, default=cb._jsonable))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("draw")
    q.add_argument("--out-dir", required=True)
    q.set_defaults(f=cmd_draw)
    q = sub.add_parser("protocol")
    q.add_argument("--seeds")
    q.add_argument("--out", required=True)
    q.add_argument("--dry-run", action="store_true")
    q.add_argument("--reviewed-digest", help="holdout: the code digest Dots accepted")
    q.set_defaults(f=cmd_protocol)
    q = sub.add_parser("alt-standard", help="development only: fit the alternative-scale standardization")
    q.add_argument("--out", required=True)
    q.add_argument("--workers", type=cb._positive, default=max(1, (os.cpu_count() or 2) - 1))
    q.set_defaults(f=cmd_alt_standard)
    q = sub.add_parser("score")
    q.add_argument("--protocol", required=True)
    q.add_argument("--seeds", required=True)
    q.add_argument("--out-dir", help="dry run only; a holdout score writes to holdout-runs/<protocol hash>")
    q.add_argument("--workers", type=cb._positive, default=max(1, (os.cpu_count() or 2) - 1))
    q.add_argument("--dry-run", action="store_true")
    q.add_argument("--draws", type=int, default=None, help="dry run only")
    q.add_argument("--reproduce", action="store_true", help="dry run: also run the §2.2 reproduction")
    q.add_argument("--allow-env-mismatch", action="store_true", help="dry run only")
    q.set_defaults(f=cmd_score)
    a = p.parse_args(argv)
    try:
        return a.f(a)
    except (Refused, cb.ConfigError) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
