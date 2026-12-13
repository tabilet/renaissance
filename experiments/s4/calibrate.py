"""Plan §5.1 on development scenes only: the fit, sigma, calibration and precision.

Subcommands, in order (each writes into --out-dir and can be resumed):

    fit        tune R2-R5 on the tuning set; identity and invariance checks;
               development rung report                       -> fit.json, dev-report.json
    sigma      fix the null noise SD on the sigma set         -> sigma-<size>.json
    calibrate  null replicates (A and B = R4 + noise)          -> attempts/calibration-<size>-<id>/
    precision  R4 against R5 on independent sets               -> attempts/precision-<size>-<id>/
    summarize  rates, pass or fail, holdout size              -> summary-<size>.json,
                                                                 summaries.jsonl (appended)
    diagnose   §5.2 diagnostics on the tuning set             -> diagnostics-dev.json

No holdout seed is read or drawn here.

Every calibration or precision run is an attempt bound to one configuration
(Dots finding 3): the code digest and commit, the fit digest, the size, the
budget, sigma and the digest of the sigma file, the bootstrap draws, the seed
space, the interval method and the limits. The attempt id is a hash of that
configuration, so a changed configuration starts a new attempt directory and
never appends to an old one; old attempts are kept. A resume reuses only an
identical configuration, repairs a last line cut by an interrupted write, and
refuses a file with duplicate or unparseable rows. The sigma file is checked
against the fit, the size and the code digest before use. summarize reads only
attempts that match the current fit, code and sigma file, and needs the
complete unique index set 0..N-1.

Processed scene records are cached under <out-dir>/records/<fit>-<code>/, keyed
by both the fit digest and the code digest, so a stopped run resumes without
recomputing and a code change never reuses an old record.

The commands check the locked environment first (env-lock.json: Python 3.13,
numpy 2.3.5, scipy 1.17.0) and refuse to run on another unless given
--allow-env-mismatch, which is recorded in every output.
"""
import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import datetime as dt
import hashlib
import json
import multiprocessing as mp
import pickle
import platform
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from experiments.m10 import scenes
from experiments.s4 import methods as me
from experiments.s4 import scoring as sc

TUNING_PER_KIND = 6
SIGMA_PAIRS = 200
TARGET_CHANGE = .10
CAL_SEED = 5_101
BOOT_SEED = 5_102
LIMITS = dict(two_sided=.07, positive=.04, harm=.04, subset_claim=.04, recovery_changed=.20)
PER_KIND = {54: 6, 108: 12}
REQUIRED = dict(calibration=1000, precision=200)
INTERVAL_METHOD = "within-kind paired percentile bootstrap, alpha .05, tie bounds (scoring.bootstrap)"
ROOT = Path(__file__).resolve().parents[2]
CODE_DIRS = ("experiments/s4", "experiments/m10", "experiments/m11")
ENV_LOCK = Path(__file__).with_name("env-lock.json")


class ConfigError(RuntimeError):
    """A file or attempt does not match the configuration in use; nothing is reused."""


def code_digest():
    """SHA-256 over every non-test Python source the S4 pipeline can import."""
    h = hashlib.sha256()
    for d in CODE_DIRS:
        for f in sorted((ROOT/d).glob("*.py")):
            if f.name.startswith("test_"):
                continue
            h.update(f"{d}/{f.name}\0".encode())
            h.update(f.read_bytes())
            h.update(b"\0")
    return h.hexdigest()


def file_digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def env_problems():
    import scipy
    lock = json.loads(ENV_LOCK.read_text())
    want_py = ".".join(lock["python"].split(".")[:2])
    have_py = ".".join(platform.python_version().split(".")[:2])
    bad = []
    if have_py != want_py:
        bad.append(f"Python {platform.python_version()}, locked {want_py}.x")
    for name, have in (("numpy", np.__version__), ("scipy", scipy.__version__)):
        if have != lock[name]:
            bad.append(f"{name} {have}, locked {lock[name]}")
    return bad


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _commit():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                              cwd=Path(__file__).resolve().parents[2]).stdout.strip()
    except OSError:
        return None


def _env():
    import scipy
    return dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                commit=_commit(), code_digest=code_digest(), env_problems=env_problems(),
                threads={v: os.environ.get(v) for v in
                         ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")})


def _dump(path, obj):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, sort_keys=True, default=_jsonable))
    tmp.replace(path)


def _jsonable(x):
    if isinstance(x, (np.floating, np.integer)):
        return x.item()
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, (set, frozenset)):
        return sorted(x)
    raise TypeError(type(x))


def load_fit(out):
    return me.Fit.from_json((Path(out)/"fit.json").read_text())


# ------------------------------------------------------------- record cache

class Records:
    def __init__(self, out, fit, code=None):
        self.dir = Path(out)/"records"/f"{fit.digest()[:16]}-{(code or code_digest())[:12]}"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.fit = fit

    def get(self, kind, seed):
        path = self.dir/f"{seed}.pkl"
        if path.exists():
            try:
                return pickle.loads(path.read_bytes())
            except Exception:
                path.unlink(missing_ok=True)
        rec = me.process(kind, seed, self.fit.standard)
        tmp = self.dir/f"{seed}.{os.getpid()}.tmp"
        tmp.write_bytes(pickle.dumps(rec, protocol=pickle.HIGHEST_PROTOCOL))
        tmp.replace(path)
        return rec

    def set(self, space, index, size):
        return [self.get(k, s) for k, s in me.scene_seeds(space, index, PER_KIND[size])]


# ------------------------------------------------------------- fit

def cmd_fit(a):
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    seeds = me.scene_seeds("tuning", 0, TUNING_PER_KIND)
    t0 = time.time()
    standard = me.fit_standard(me.collect_strengths(seeds))
    with mp.Pool(a.workers) as pool:
        records = pool.starmap(_process_controls, [(k, s, standard) for k, s in seeds])
    fit = me.fit(records, standard)
    (out/"fit.json").write_text(fit.to_json())
    budget = fit.budget(len(records))
    invariance = {kind: me.r4_invariance(kind, s, standard)
                  for kind, s in me.scene_seeds("tuning", 0, 1)}
    report = dict(created=_now(), env=_env(), fit_digest=fit.digest(), seconds=time.time() - t0,
                  tuning_seeds=seeds, fit_report=fit.report,
                  identity=me.identity_check(records, fit, budget),
                  r4_invariance=invariance,
                  rungs=me.rung_summary(records, fit, budget),
                  flow_indeterminate=sum(r["controls"]["flow_counts"]["indeterminate"] for r in records),
                  note="Development scenes only. Controls R0, R1 and flow are not the primary result.")
    _dump(out/"dev-report.json", report)
    ok = report["identity"]["passed"] and all(all(v.values()) for v in invariance.values())
    print(json.dumps(dict(fit_digest=fit.digest(), budget_54=fit.budget(54), budget_108=fit.budget(108),
                          identity=report["identity"]["passed"], invariance=invariance,
                          r4=report["rungs"]["R4"]["found"], r5=report["rungs"]["R5"]["found"]),
                     default=_jsonable))
    return 0 if ok else 1


def _process_controls(kind, seed, standard):
    return me.process(kind, seed, standard, controls=True)


# ------------------------------------------------------------- sigma

def _r4_scenes(records, fit):
    return [me.scene_of(r, me.score(r, fit, "R4")) for r in records]


def _noisy(base, rng, sigma):
    return [sc.Scene(kind=s.kind, scores=s.scores + rng.normal(scale=sigma, size=len(s.scores)),
                     axis_counts=s.axis_counts, cand_truth_iou=s.cand_truth_iou,
                     cand_cand_iou=s.cand_cand_iou, n_truth=s.n_truth, label=s.label)
            for s in base]


def _chosen(sel):
    return {(i, int(k)) for i, f in enumerate(sel.fixed) for k in f} | \
        {(i, int(k)) for i, t in enumerate(sel.tied) for k in t}


def change_fraction(base, budget, sigma, seed, pairs=SIGMA_PAIRS):
    rng = np.random.default_rng(seed)
    fr = []
    for _ in range(pairs):
        sa = sc.select(_noisy(base, rng, sigma), budget)
        sb = sc.select(_noisy(base, rng, sigma), budget)
        fr.append(len(_chosen(sa) - _chosen(sb))/max(1, budget))
    return float(np.mean(fr))


def cmd_sigma(a):
    out = Path(a.out_dir)
    fit = load_fit(out)
    recs = Records(out, fit)
    records = _map_sets(recs, "sigma", [0], a.size, a.workers)[0]
    base = _r4_scenes(records, fit)
    budget = fit.budget(len(records))
    scale = float(np.std(np.concatenate([s.scores for s in base])))
    lo, hi = 0., scale
    while change_fraction(base, budget, hi, CAL_SEED) < TARGET_CHANGE:
        hi *= 2
    trace = []
    for _ in range(a.steps):
        mid = (lo + hi)/2
        f = change_fraction(base, budget, mid, CAL_SEED)
        trace.append((mid, f))
        lo, hi = (mid, hi) if f < TARGET_CHANGE else (lo, mid)
    sigma = (lo + hi)/2
    if a.sigma_scale != 1:
        sigma *= a.sigma_scale
    res = dict(created=_now(), env=_env(), fit_digest=fit.digest(), code_digest=code_digest(),
               size=a.size, budget=budget,
               sigma=sigma, sigma_scale=a.sigma_scale, s4_sd=scale,
               change_fraction=change_fraction(base, budget, sigma, CAL_SEED + 1), trace=trace,
               seeds=me.scene_seeds("sigma", 0, PER_KIND[a.size]))
    _dump(out/f"sigma-{a.size}.json", res)
    print(json.dumps({k: res[k] for k in ("sigma", "change_fraction", "budget")}))
    return 0


# ------------------------------------------------------------- replicates

def _map_sets(recs, space, indices, size, workers):
    jobs = [(space, i, size) for i in indices]
    if workers <= 1:
        return [recs.set(*j) for j in jobs]
    with mp.Pool(workers, initializer=_init, initargs=(recs,)) as pool:
        return pool.starmap(_set_job, jobs)


_RECS = None


def _init(recs):
    global _RECS
    _RECS = recs


def _set_job(space, index, size):
    return _RECS.set(space, index, size)


def _claims(boot):
    ps = {k: boot[k]["p"] for k in me.SUBSETS if boot.get(k)}
    rej = sc.holm(ps) if ps else {}
    return {k: bool(v) for k, v in rej.items()}


def calibration_replicate(index, size, sigma, draws):
    fit, recs = _RECS.fit, _RECS
    t0 = time.time()
    records = recs.set("calibration", index, size)
    base = _r4_scenes(records, fit)
    budget = fit.budget(len(records))
    rng = np.random.default_rng([CAL_SEED, size, index])
    A, B = _noisy(base, rng, sigma), _noisy(base, rng, sigma)
    sa, sb = sc.select(A, budget), sc.select(B, budget)
    ba, bb = sc.bounds(A, sa), sc.bounds(B, sb)
    boot = sc.bootstrap(A, B, budget, draws, [BOOT_SEED, size, index], me.SUBSETS)
    claims = _claims(boot)
    n = sum(s.n_truth for s in A)
    return dict(index=index, size=size, n_truth=n, T=sc.target(n), budget=budget, sigma=sigma,
                changed_selection=_chosen(sa) != _chosen(sb),
                changed_recovery=ba != bb, recovery_A=ba, recovery_B=bb,
                L=boot["L"], U=boot["U"], two_sided=boot["L"] > 0 or boot["U"] < 0,
                positive=boot["L"] > 0, harm=boot["U"] < 0,
                subsets={k: boot.get(k) for k in me.SUBSETS}, subset_claims=claims,
                subset_claim=any(claims.values()), draws=draws, seconds=time.time() - t0)


def precision_set(index, size, sigma, draws):
    fit, recs = _RECS.fit, _RECS
    t0 = time.time()
    records = recs.set("precision", index, size)
    r4 = me.rung_scenes(records, fit, "R4")
    r5 = me.rung_scenes(records, fit, "R5")
    budget = fit.budget(len(records))
    s4, s5 = sc.select(r4, budget), sc.select(r5, budget)
    boot = sc.bootstrap(r4, r5, budget, draws, [BOOT_SEED + 1, size, index], me.SUBSETS)
    n = sum(s.n_truth for s in r4)
    subsets = {}
    for k, members in me.SUBSETS.items():
        b = boot.get(k)
        nS = sum(s.n_truth for s in r4 if s.kind in members)
        subsets[k] = None if b is None else dict(L_S=b["L_S"], U_S=b["U_S"], N_S=nS,
                                                  T_S=sc.target(nS), half_width=(b["U_S"] - b["L_S"])/2,
                                                  p=b["p"])
    return dict(index=index, size=size, n_truth=n, T=sc.target(n), budget=budget,
                L=boot["L"], U=boot["U"], half_width=(boot["U"] - boot["L"])/2,
                r4=sc.bounds(r4, s4), r5=sc.bounds(r5, s5), spend=(s4.spend, s5.spend),
                flagged_share=sc.flagged_share(r5, s5), subsets=subsets,
                draws=draws, seconds=time.time() - t0)


def _job(kind, index, size, sigma, draws):
    f = calibration_replicate if kind == "calibration" else precision_set
    return f(index, size, sigma, draws)


def load_sigma(out, size, fit, code):
    """The sigma file for this size, checked against the fit and the code."""
    path = Path(out)/f"sigma-{size}.json"
    if not path.exists():
        raise ConfigError(f"{path} is missing; run sigma first")
    info = json.loads(path.read_text())
    for key, want in (("fit_digest", fit.digest()), ("size", size), ("code_digest", code)):
        if info.get(key) != want:
            raise ConfigError(f"{path.name}: {key} is {info.get(key)!r}, the current one is {want!r}; "
                              "rerun sigma")
    return info, file_digest(path)


def attempt_config(kind, out, size, draws, fit, code=None):
    code = code or code_digest()
    cfg = dict(kind=kind, size=size, fit_digest=fit.digest(), code_digest=code, commit=_commit(),
               budget=fit.budget(size), draws=draws, per_kind=PER_KIND[size],
               seed_space=dict(space=kind, bases=me.SEED_BASE, cal_seed=CAL_SEED, boot_seed=BOOT_SEED),
               interval_method=INTERVAL_METHOD, limits=LIMITS, sigma=None, sigma_file_digest=None)
    if kind == "calibration":
        info, digest = load_sigma(out, size, fit, code)
        cfg.update(sigma=info["sigma"], sigma_file_digest=digest)
    return cfg


def attempt_id(cfg):
    # The commit is recorded but not hashed: the code digest already covers the
    # sources, and a commit of unrelated files must not orphan a run.
    key = {k: v for k, v in cfg.items() if k != "commit"}
    return hashlib.sha256(json.dumps(key, sort_keys=True, default=_jsonable).encode()).hexdigest()[:16]


def attempt_dir(out, cfg):
    return Path(out)/"attempts"/f"{cfg['kind']}-{cfg['size']}-{attempt_id(cfg)}"


def read_rows(path, repair=False):
    """Rows of an attempt file. A last line cut by an interrupted write is
    dropped (and cut from the file when repair is set); any other bad line, or a
    repeated index, raises ConfigError."""
    path = Path(path)
    if not path.exists():
        return []
    data = path.read_bytes()
    cut = 0
    if data and not data.endswith(b"\n"):
        cut = len(data) - (data.rfind(b"\n") + 1)
        data = data[:len(data) - cut]
        if repair:
            with open(path, "r+b") as fh:
                fh.truncate(len(data))
    rows, seen = [], set()
    for n, line in enumerate(data.decode().splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            i = row["index"]
        except (ValueError, KeyError) as e:
            raise ConfigError(f"{path}: line {n} is not a complete row ({e})")
        if i in seen:
            raise ConfigError(f"{path}: index {i} appears twice")
        seen.add(i)
        rows.append(row)
    return rows


def open_attempt(out, cfg):
    """Create the attempt directory, or check that an existing one has exactly cfg."""
    d = attempt_dir(out, cfg)
    cfg_path = d/"config.json"
    if cfg_path.exists():
        old = json.loads(cfg_path.read_text())
        skip = ("commit", "created", "env")
        same = {k: v for k, v in old.items() if k not in skip} == \
            json.loads(json.dumps({k: v for k, v in cfg.items() if k not in skip}, default=_jsonable))
        if not same:
            raise ConfigError(f"{d} holds another configuration; refusing to append")
    else:
        d.mkdir(parents=True, exist_ok=True)
        _dump(cfg_path, dict(cfg, created=_now(), env=_env()))
    return d


def _run(a, kind, count):
    out = Path(a.out_dir)
    fit = load_fit(out)
    code = code_digest()
    cfg = attempt_config(kind, out, a.size, a.draws, fit, code)
    d = open_attempt(out, cfg)
    path = d/"rows.jsonl"
    rows = read_rows(path, repair=True)
    for r in rows:
        if r.get("fit_digest") != fit.digest() or r.get("attempt") != attempt_id(cfg):
            raise ConfigError(f"{path}: row {r.get('index')} belongs to another attempt")
    done = {r["index"] for r in rows}
    todo = [i for i in range(count) if i not in done]
    print(f"{kind} size {a.size}, attempt {d.name}: {len(done)} done, {len(todo)} to run, "
          f"{a.workers} workers", flush=True)
    recs = Records(out, fit, code)
    args = [(kind, i, a.size, cfg["sigma"], a.draws) for i in todo]
    t0 = time.time()
    with open(path, "a") as fh:
        if a.workers <= 1:
            _init(recs)
            it = (_job(*x) for x in args)
            pool = None
        else:
            pool = mp.Pool(a.workers, initializer=_init, initargs=(recs,))
            it = pool.imap_unordered(_star, args)
        try:
            for k, row in enumerate(it, 1):
                row["fit_digest"] = fit.digest()
                row["attempt"] = attempt_id(cfg)
                fh.write(json.dumps(row, default=_jsonable) + "\n")
                fh.flush()
                if k % max(1, a.progress) == 0 or k == len(args):
                    rate = (time.time() - t0)/k
                    print(f"  {len(done) + k}/{count}  {rate:.1f} s each, about "
                          f"{rate*(len(args) - k)/3600:.1f} h left", flush=True)
        finally:
            if pool is not None:
                pool.close()
                pool.join()
    return 0


def _star(x):
    return _job(*x)


def cmd_calibrate(a):
    return _run(a, "calibration", a.replicates)


def cmd_precision(a):
    return _run(a, "precision", a.sets)


# ------------------------------------------------------------- diagnostics

DIAG_SEED = 5_103


def _variants_job(kind, seed, standard, donors):
    from experiments.s4 import diagnostics as dg
    return dg.scene_variants(kind, seed, standard, donors, seed_rng=DIAG_SEED)


def cmd_diagnose(a):
    """§5.2 on the tuning set (development only): each diagnostic against R4."""
    from experiments.s4 import diagnostics as dg
    out = Path(a.out_dir)
    fit = load_fit(out)
    seeds = me.scene_seeds("tuning", 0, TUNING_PER_KIND)
    recs = Records(out, fit)
    records = [recs.get(k, s) for k, s in seeds]
    donors = dg.donor_table(seeds, np.random.default_rng(DIAG_SEED))
    with mp.Pool(a.workers) as pool:
        var = pool.starmap(_variants_job, [(k, s, fit.standard, donors[s]) for k, s in seeds])
    budget = fit.budget(len(records))
    r4 = me.rung_scenes(records, fit, "R4")
    r5 = me.rung_scenes(records, fit, "R5")
    observed = sc.bootstrap(r4, r5, budget, a.draws, DIAG_SEED)
    s4 = sc.select(r4, budget)
    point4 = sc.bounds(r4, s4)
    res = dict(created=_now(), env=_env(), fit_digest=fit.digest(), budget=budget, draws=a.draws,
               observed=dict(interval=observed, point=dict(R4=point4, R5=sc.bounds(r5, sc.select(r5, budget)))),
               divergence_solves=dg.solve_summary(var),
               note="Development scenes only; diagnostics are not gates (plan §5.2).")
    for name in ("zero", "divergence_removed"):
        x = dg.r5_with(records, fit, [v[name] for v in var])
        res[name] = dict(interval=sc.bootstrap(r4, x, budget, a.draws, DIAG_SEED),
                         point=sc.bounds(x, sc.select(x, budget)))
    for name in ("shuffle", "rotation"):
        xs = [dg.r5_with(records, fit, [v[name][k] for v in var]) for k in range(dg.REPEATS)]
        res[name] = dict(interval=dg.averaged_bootstrap(r4, xs, budget, a.draws, DIAG_SEED),
                         point_mean=[float(np.mean([sc.bounds(x, sc.select(x, budget))[i] for x in xs]))
                                     for i in (0, 1)])
    _dump(out/"diagnostics-dev.json", res)
    print(json.dumps({k: res[k] for k in ("observed", "zero", "divergence_removed", "shuffle", "rotation",
                                          "divergence_solves")}, default=_jsonable))
    return 0


# ------------------------------------------------------------- summary

def matching_attempt(out, kind, size, fit, code, draws=None):
    """The rows of the one attempt that matches the current fit, code and sigma
    file, with the complete unique index set 0..N-1. Returns (rows, info)."""
    try:
        want = attempt_config(kind, out, size, draws or 0, fit, code)
    except ConfigError as e:
        return [], dict(status=str(e))
    found = []
    for cfg_path in sorted((Path(out)/"attempts").glob(f"{kind}-{size}-*/config.json")):
        cfg = json.loads(cfg_path.read_text())
        keys = ("fit_digest", "code_digest", "size", "sigma_file_digest", "seed_space",
                "interval_method", "limits", "budget")
        if all(json.dumps(cfg.get(k), sort_keys=True) ==
               json.dumps(want[k], sort_keys=True, default=_jsonable) for k in keys) \
                and (draws is None or cfg["draws"] == draws):
            found.append(cfg_path.parent)
    if not found:
        return [], dict(status="no matching attempt")
    if len(found) > 1:
        return [], dict(status="more than one matching attempt (different draws); name --draws",
                        attempts=[f.name for f in found])
    cfg = json.loads((found[0]/"config.json").read_text())
    rows = read_rows(found[0]/"rows.jsonl")
    own = found[0].name.rsplit("-", 1)[1]
    if attempt_id({k: v for k, v in cfg.items() if k not in ("created", "env")}) != own:
        raise ConfigError(f"{found[0]}: config.json does not hash to the directory's attempt id")
    for r in rows:
        if r.get("attempt") != own or r.get("draws") != cfg["draws"]:
            raise ConfigError(f"{found[0]}: row {r.get('index')} has attempt {r.get('attempt')!r} "
                              f"and draws {r.get('draws')!r}; the attempt is {own} with "
                              f"{cfg['draws']} draws")
    n = REQUIRED[kind]
    have = {r["index"] for r in rows}
    use = sorted((r for r in rows if r["index"] < n), key=lambda r: r["index"])
    missing = sorted(set(range(n)) - have)
    info = dict(attempt=found[0].name, draws=cfg["draws"], rows=len(rows), required=n, missing=len(missing),
                first_missing=missing[:10], extra=len(have - set(range(n))),
                complete=not missing)
    if any(r.get("fit_digest") != fit.digest() for r in use):
        raise ConfigError(f"{found[0]}: rows from another fit")
    info["status"] = "complete" if not missing else "incomplete"
    return use, info


def summarize(out, size, draws=None):
    out = Path(out)
    fit = load_fit(out)
    code = code_digest()
    cal, cal_info = matching_attempt(out, "calibration", size, fit, code, draws)
    pre, pre_info = matching_attempt(out, "precision", size, fit, code, draws)
    if cal and pre and cal_info["draws"] != pre_info["draws"]:
        raise ConfigError(f"calibration attempt {cal_info['attempt']} has {cal_info['draws']} draws and "
                          f"precision attempt {pre_info['attempt']} has {pre_info['draws']}; "
                          "summarize needs the same draws in both (name --draws)")
    if not cal_info.get("complete"):
        cal = cal if cal_info.get("status") == "incomplete" else []
    if not pre_info.get("complete"):
        pre = pre if pre_info.get("status") == "incomplete" else []
    res = dict(created=_now(), env=_env(), fit_digest=fit.digest(), code_digest=code, size=size,
               limits=LIMITS, attempts=dict(calibration=cal_info, precision=pre_info))
    if cal:
        rate = {k: float(np.mean([r[k] for r in cal])) for k in
                ("two_sided", "positive", "harm", "subset_claim", "changed_recovery", "changed_selection")}
        mc_se = {k: float(np.sqrt(v*(1 - v)/len(cal))) for k, v in rate.items()}
        nondegenerate = rate["changed_selection"] == 1. and rate["changed_recovery"] >= LIMITS["recovery_changed"]
        complete = bool(cal_info.get("complete"))
        passed = (complete and nondegenerate and rate["two_sided"] <= LIMITS["two_sided"]
                  and rate["positive"] <= LIMITS["positive"] and rate["harm"] <= LIMITS["harm"])
        res["calibration"] = dict(replicates=len(cal), sigma=cal[0]["sigma"], rates=rate, mc_se=mc_se,
                                  nondegenerate=nondegenerate, passed=passed,
                                  subsets_formal=rate["subset_claim"] <= LIMITS["subset_claim"],
                                  complete=complete)
    if pre:
        hw = [r["half_width"] for r in pre]
        T = sc.target(int(np.median([r["n_truth"] for r in pre])))
        res["precision"] = dict(sets=len(pre), median_half_width=float(np.median(hw)), T=T,
                                median_n_truth=float(np.median([r["n_truth"] for r in pre])),
                                meets_target=float(np.median(hw)) <= T,
                                complete=bool(pre_info.get("complete")),
                                max_flagged_share=max((r["flagged_share"] or 0.) for r in pre),
                                subsets={k: dict(median_half_width=float(np.median(
                                    [r["subsets"][k]["half_width"] for r in pre if r["subsets"][k]])),
                                    T=sc.target(int(np.median([r["subsets"][k]["N_S"] for r in pre
                                                               if r["subsets"][k]]))))
                                    for k in me.SUBSETS})
        for k, v in res["precision"]["subsets"].items():
            v["exploratory_only"] = v["median_half_width"] > v["T"]
    cal_ok = res.get("calibration", {}).get("passed", False)
    p = res.get("precision")
    if not (p and p["complete"] and res.get("calibration", {}).get("complete")):
        res["holdout_size"] = "not decided: calibration or precision incomplete"
    elif not p["meets_target"]:
        res["holdout_size"] = ("repeat calibration and precision at 108" if size == 54
                               else "benchmark only (precision rule)")
    elif cal_ok:
        res["holdout_size"] = size
    else:
        res["holdout_size"] = "not decided: calibration did not pass at this size"
    if "calibration" in res and not res["calibration"]["passed"]:
        res["note"] = ("Calibration did not pass: revise the interval method or raise sigma on "
                       "development scenes and rerun (plan §5.1 steps 3 and 5).")
    return res


def cmd_summarize(a):
    res = summarize(a.out_dir, a.size, a.draws)
    _dump(Path(a.out_dir)/f"summary-{a.size}.json", res)
    with open(Path(a.out_dir)/"summaries.jsonl", "a") as fh:
        fh.write(json.dumps(res, default=_jsonable) + "\n")
    print(json.dumps({k: res.get(k) for k in ("attempts", "calibration", "precision", "holdout_size")},
                     indent=1, default=_jsonable))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(q, workers=True):
        q.add_argument("--out-dir", required=True)
        q.add_argument("--allow-env-mismatch", action="store_true",
                       help="run although the environment differs from env-lock.json (recorded)")
        if workers:
            q.add_argument("--workers", type=_positive, default=max(1, (os.cpu_count() or 2) - 1))
        return q
    common(sub.add_parser("fit")).set_defaults(f=cmd_fit)
    q = common(sub.add_parser("sigma"))
    q.add_argument("--size", type=int, choices=(54, 108), default=54)
    q.add_argument("--steps", type=int, default=12)
    q.add_argument("--sigma-scale", type=float, default=1.)
    q.set_defaults(f=cmd_sigma)
    q = common(sub.add_parser("calibrate"))
    q.add_argument("--size", type=int, choices=(54, 108), default=54)
    q.add_argument("--replicates", type=int, default=1000)
    q.add_argument("--draws", type=int, default=2000)
    q.add_argument("--progress", type=int, default=10)
    q.set_defaults(f=cmd_calibrate)
    q = common(sub.add_parser("precision"))
    q.add_argument("--size", type=int, choices=(54, 108), default=54)
    q.add_argument("--sets", type=int, default=200)
    q.add_argument("--draws", type=int, default=2000)
    q.add_argument("--progress", type=int, default=10)
    q.set_defaults(f=cmd_precision)
    q = common(sub.add_parser("diagnose"))
    q.add_argument("--draws", type=int, default=1000)
    q.set_defaults(f=cmd_diagnose)
    q = common(sub.add_parser("summarize"), workers=False)
    q.add_argument("--size", type=int, choices=(54, 108), default=54)
    q.add_argument("--draws", type=int, default=None,
                   help="pick the attempts with these draws when more than one matches")
    q.set_defaults(f=cmd_summarize)
    a = p.parse_args(argv)
    bad = env_problems()
    if bad:
        print("environment differs from env-lock.json: " + "; ".join(bad), file=sys.stderr)
        if not a.allow_env_mismatch:
            print("refusing to run; pass --allow-env-mismatch to override (it is recorded)", file=sys.stderr)
            return 2
    try:
        return a.f(a)
    except ConfigError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 3


def _positive(x):
    n = int(x)
    if n < 1:
        raise argparse.ArgumentTypeError("workers must be at least 1")
    return n


if __name__ == "__main__":
    sys.exit(main())
