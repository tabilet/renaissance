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
    score      the holdout, once (plan §5.3 step 4)          -> <out-dir>/holdout-result.json
               It refuses unless the protocol file is committed and unchanged,
               the code digest, fit, seeds and environment match the protocol,
               and no result exists. A run stopped partway can be resumed: the
               per-scene records are cached, every start is logged, and the
               result file is written once.

`--dry-run` runs protocol and score on development seeds, with fewer draws if
asked, without the git checks, and labels everything a development dry run.
It never reads a holdout seed file, and its output is no holdout result.

The protocol fixes, before scoring: the code commit and digest and the
environment lock; the seed hash; every rung's settings (the development fit,
the pipeline and flow settings); the budget rule and B; the tie treatment; the
primary configuration and the sensitivity grid; the calibration settings and
result (the d5da4eb summary, accepted by Dots in 9425c12) and the diagnostic
definitions; N and the targets; and the verdict rules.
"""
import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import hashlib
import json
import multiprocessing as mp
import pickle
import secrets
import subprocess
import sys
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

PRIMARY = dict(comparison="R5 against R4", scenes="all kinds pooled", frame="fitted moving frame",
               boundary_factor=1.0, scales=list(pl.PipelineConfig().scales), budget="B")
SENSITIVITY = {
    "frame_zero": "R5 velocity block in a frame at rest",
    "frame_true": "R5 velocity block in the known synthetic drift frame",
    "boundary_0.85": "R5 face flux over half-widths times 0.85",
    "boundary_1.15": "R5 face flux over half-widths times 1.15",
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


def check_seeds(seeds, dry_run=False):
    if set(seeds) != set(scenes.KINDS):
        raise Refused("seed file must list every kind and no other")
    flat = [s for xs in seeds.values() for s in xs]
    if any(len(xs) != PER_KIND for xs in seeds.values()) or len(set(flat)) != len(flat):
        raise Refused(f"seed file must hold {PER_KIND} distinct seeds per kind")
    if not dry_run and any(not SEED_RANGE[0] <= s < SEED_RANGE[1] for s in flat):
        raise Refused("holdout seeds must lie in the reserved holdout range")
    if not dry_run and set(flat) & reserved_seeds():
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


def build_protocol(seeds_path, dry_run=False):
    seeds_raw = json.loads(Path(seeds_path).read_text())
    seeds = check_seeds(seeds_raw, dry_run)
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
    return dict(
        label="DEVELOPMENT DRY RUN, not a holdout protocol" if dry_run else "S4 new holdout protocol",
        plan=dict(file=plan["plan"], sha256=plan["plan_sha256"],
                  amendments=[dict(id=x["id"], file=x["file"], status=x["status"]) for x in plan["amendments"]]),
        code=dict(commit=_git("rev-parse", "HEAD")[1], code_digest=cb.code_digest(),
                  dirs=list(cb.CODE_DIRS), changed_since_calibration=changed,
                  env_lock=json.loads(cb.ENV_LOCK.read_text())),
        seeds=dict(sha256=sha256(seeds_path), scenes=len(seeds), per_kind=PER_KIND,
                   kinds=list(scenes.KINDS), range=list(SEED_RANGE)),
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
                         residual=dg.RESIDUAL, seed=DIAG_SEED,
                         reading="not gates; each gain is reported against the observed gain"),
        targets=targets(counts),
        verdict=dict(rows=sc.ROWS, flag_limit=sc.FLAG_LIMIT, holm_level=HOLM_LEVEL,
                     order="first row that applies, 0 to 6 (plan §6.3)",
                     checks="R4/R5 exact identity and R4 velocity invariance on every holdout scene; "
                            "archive hashes and §2.2 reproduction; spend and flagged share on actual spend"),
        score_once=True, result=RESULT,
    )


def cmd_protocol(a):
    seeds = a.seeds
    if a.dry_run and seeds is None:
        seeds = dev_seed_file(Path(a.out).with_name("dev-seeds.json"))
    proto = build_protocol(seeds, a.dry_run)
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


def rung_report(records, fit, budget):
    """Plan §6.2 per rung: found, gains and losses with identities, false positives,
    unassessable and flagged candidates, spend, follow-ups to reach R4."""
    out = me.rung_summary(records, fit, budget)
    r4 = me.rung_scenes(records, fit, "R4")
    r4_lo = sc.bounds(r4, sc.select(r4, budget))[0]
    unassessable = dict(ineligible=sum(r["counts"]["ineligible"] for r in records),
                        ambiguous=sum(r["counts"]["ambiguous"] for r in records))
    for rung, v in out.items():
        x = me.rung_scenes(records, fit, rung)
        s = sc.select(x, budget)
        lo, hi = v["found"]
        v["false_positives"] = (s.spend - hi, s.spend - lo)
        v["followups_to_reach_R4"] = followups_to_reach(x, r4_lo)
        if rung in ("R3", "R4", "R5"):
            v["unassessable"] = unassessable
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
    def __init__(self, out):
        self.dir = Path(out)/"records"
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


def _cmp_job(task):
    kind, args = task
    if kind == "assess":
        return assess(*args[0], **args[1])
    if kind == "averaged":
        return dg.averaged_bootstrap(*args)
    raise ValueError(kind)


# ------------------------------------------------------------------ score

def verify(proto_path, seeds_path, dry_run, allow_env_mismatch):
    proto = json.loads(Path(proto_path).read_text())
    problems = []
    if not dry_run:
        full = Path(proto_path).resolve()
        rel = str(full.relative_to(ROOT)) if full.is_relative_to(ROOT) else None
        if rel is None or _git("ls-files", "--error-unmatch", rel)[0] or \
                _git("diff", "--quiet", "HEAD", "--", rel)[0]:
            problems.append("the protocol file is not committed, or differs from the committed copy")
        if _git("merge-base", "--is-ancestor", proto["code"]["commit"], "HEAD")[0]:
            problems.append("the protocol's code commit is not in this checkout's history")
        if proto["label"].startswith("DEVELOPMENT"):
            problems.append("this is a dry-run protocol")
    if cb.code_digest() != proto["code"]["code_digest"]:
        problems.append("the code digest differs from the protocol's")
    if sha256(seeds_path) != proto["seeds"]["sha256"]:
        problems.append("the seed file's hash differs from the protocol's")
    if sha256(FIT) != proto["rungs"]["fit_sha256"]:
        problems.append("fit.json differs from the protocol's")
    if sha256(ALT_STANDARD) != proto["sensitivity"]["alt_scales_standard"]["sha256"]:
        problems.append("the alternative-scale standardization differs from the protocol's")
    bad = cb.env_problems()
    if bad and not allow_env_mismatch:
        problems.append("environment differs from env-lock.json: " + "; ".join(bad))
    if problems:
        raise Refused("; ".join(problems))
    return proto, bad


def score(proto_path, seeds_path, out_dir, *, workers=1, dry_run=False, draws=None,
          allow_env_mismatch=False, reproduce=True):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    result_path = out/(DRY_RESULT if dry_run else RESULT)
    if result_path.exists():
        raise Refused(f"{result_path} exists: the holdout is scored once (plan §5.3 step 4)")
    proto, env_bad = verify(proto_path, seeds_path, dry_run, allow_env_mismatch)
    draws = draws if (dry_run and draws) else proto["interval"]["draws"]
    with open(out/"starts.jsonl", "a") as fh:
        fh.write(json.dumps(dict(started=cb._now(), env=cb._env(), protocol_sha256=sha256(proto_path),
                                 dry_run=dry_run, draws=draws)) + "\n")
    t0 = time.time()
    seeds = check_seeds(json.loads(Path(seeds_path).read_text()), dry_run)
    fit = me.Fit.from_json(FIT.read_text())
    alt_std = {k: tuple(v) for k, v in json.loads(ALT_STANDARD.read_text())["standard"].items()}
    budget = proto["budget"]["B"]
    if budget != fit.budget(len(seeds)):
        raise Refused("B differs from the fit's budget for this many scenes")
    status = proto["calibration"]
    tg = proto["targets"]
    cache = Cache(out)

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
        rep_dir = out/"reproduction"
        rep_file = rep_dir/"reproduction-report.json"
        rep = json.loads(rep_file.read_text()) if rep_file.exists() else archive.reproduce(rep_dir)
        reproduction = dict(passed=rep["passed"], hash_mismatches=rep["hash_mismatches"],
                            report=str(rep_file.relative_to(out)))
    else:
        reproduction = dict(passed=None, note="not run (dry run without --reproduce)")
    reproduction_ok = bool(reproduction["passed"]) if reproduce else dry_run
    checks_passed = bool(identity["passed"] and inv_ok and reproduction_ok and not env_bad)
    checks = dict(passed=checks_passed, identity=identity,
                  r4_invariance=dict(passed=inv_ok, failed=[dict(kind=k, seed=s, result=v)
                                                            for (k, s), v in zip(seeds, invariance)
                                                            if not all(v.values())]),
                  reproduction=reproduction, environment_problems=env_bad)

    # 3. Comparisons: primary, sensitivity grid and §5.2 diagnostics, one bootstrap stream each.
    r4 = me.rung_scenes(records, fit, "R4")
    r5 = me.rung_scenes(records, fit, "R5")
    a4 = me.rung_scenes(alt, fit, "R4")
    a5 = me.rung_scenes(alt, fit, "R5")
    common = dict(T=tg["T"], draws=draws, seed=BOOT_SEED, status=status, checks_passed=checks_passed)
    variants_r5 = {name: r5_variant(records, fit, name) for name in
                   ("frame_zero", "frame_true", "boundary_0.85", "boundary_1.15")}
    diag = {name: dg.r5_with(records, fit, [v[name] for v in variants])
            for name in ("zero", "divergence_removed")}
    repeated = {name: [dg.r5_with(records, fit, [v[name][k] for v in variants]) for k in range(dg.REPEATS)]
                for name in ("shuffle", "rotation")}
    jobs = [("assess", ((r4, r5, budget), dict(common, subsets=me.SUBSETS,
                                                targets_=tg["subsets"])))]
    jobs += [("assess", ((r4, x, budget), common)) for x in variants_r5.values()]
    jobs += [("assess", ((a4, a5, budget), common))]
    jobs += [("assess", ((r4, x, budget), common)) for x in diag.values()]
    jobs += [("averaged", (r4, xs, budget, draws, BOOT_SEED, ALPHA)) for xs in repeated.values()]
    if workers <= 1:
        res = [_cmp_job(j) for j in jobs]
    else:
        with mp.Pool(min(workers, len(jobs))) as pool:
            res = pool.map(_cmp_job, jobs, chunksize=1)
    primary = res[0]
    sens_names = list(variants_r5) + ["alt_scales"]
    sensitivity = {}
    for name, r in zip(sens_names, res[1:1 + len(sens_names)]):
        r.update(definition=SENSITIVITY[name], changes_verdict_row=r["row"] != primary["row"])
        sensitivity[name] = r
    sensitivity["alt_scales"]["point_gain"] = point_gain(a4, a5, budget)
    observed_point = point_gain(r4, r5, budget)
    mid = sum(observed_point)/2
    diagnostics = {}
    k = 1 + len(sens_names)
    for name, x in diag.items():
        r = res[k]
        k += 1
        pg = point_gain(r4, x, budget)
        diagnostics[name] = dict(interval=dict(L=r["L"], U=r["U"], draws=draws), point_gain=pg,
                                 fraction_of_observed=(sum(pg)/2/mid) if mid > 0 else None)
    for name, xs in repeated.items():
        r = res[k]
        k += 1
        pgs = [point_gain(r4, x, budget) for x in xs]
        pg = (float(np.mean([p[0] for p in pgs])), float(np.mean([p[1] for p in pgs])))
        diagnostics[name] = dict(interval=r, point_gain_mean=pg,
                                 fraction_of_observed=(sum(pg)/2/mid) if mid > 0 else None)
    diagnostics["divergence_solves"] = dg.solve_summary(variants)
    diagnostics["reading"] = ("Not gates (plan §5.2). " + (
        "The pooled observed gain is zero or negative, so any subset reading is exploratory."
        if mid <= 0 else "A diagnostic keeping most of the gain is reported in narrow terms."))

    result = dict(
        label=proto["label"], created=cb._now(), env=cb._env(), seconds=time.time() - t0,
        protocol=dict(file=str(proto_path), sha256=sha256(proto_path)),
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
    _write_new(result_path, result)
    return result


def cmd_score(a):
    if a.dry_run and a.seeds is None:
        raise Refused("--seeds is required")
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
    q.set_defaults(f=cmd_protocol)
    q = sub.add_parser("alt-standard", help="development only: fit the alternative-scale standardization")
    q.add_argument("--out", required=True)
    q.add_argument("--workers", type=cb._positive, default=max(1, (os.cpu_count() or 2) - 1))
    q.set_defaults(f=cmd_alt_standard)
    q = sub.add_parser("score")
    q.add_argument("--protocol", required=True)
    q.add_argument("--seeds", required=True)
    q.add_argument("--out-dir", required=True)
    q.add_argument("--workers", type=cb._positive, default=max(1, (os.cpu_count() or 2) - 1))
    q.add_argument("--dry-run", action="store_true")
    q.add_argument("--draws", type=int, default=None, help="dry run only")
    q.add_argument("--reproduce", action="store_true", help="dry run: also run the §2.2 reproduction")
    q.add_argument("--allow-env-mismatch", action="store_true")
    q.set_defaults(f=cmd_score)
    a = p.parse_args(argv)
    try:
        return a.f(a)
    except (Refused, cb.ConfigError) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
