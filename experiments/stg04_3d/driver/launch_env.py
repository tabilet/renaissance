"""The launch environment: an explicit, reviewed set of names with fixed values, bound in the
run's manifest, passed to every launch (Enzo, its reloads, the analysis worker) in place of the
controller's own environment (STG-04 step 2b-2 part 2 W1; Dots, Dec 27 10:57 UTC, item 2).

- No ambient variable passes: nothing of the controller's environment reaches a launch, so
  credentials, tokens and unrelated settings never do, and none is written to the manifest or
  a log.
- Fixed values: the locale, one OpenMP thread, no user site packages, no bytecode written.
- Paths only from verified places: PATH is the directories of the verified launcher and
  interpreter, then /usr/bin and /bin; PYTHONPATH is this checkout; HOME and TMPDIR are the
  run's own directories, so no user MPI or HDF5 configuration is read; LD_LIBRARY_PATH only
  when the approved plan names its directories.
- MPI settings only as an approved mapping of exact OMPI_MCA_ names and values, never by prefix.
- The controller's own markers are added at each launch under an exact contract (MARKERS);
  anything else added at launch is refused.
"""
import os

FIXED = {"LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "OMP_NUM_THREADS": "1",
         "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"}
# the controller's markers, set per launch (the attempt's marker, the worker's marker, record
# and parent, the shim's parent identity, and the shim's test hold point)
MARKERS = {"STG04_ATTEMPT", "STG04_WORKER", "STG04_WORKER_PARENT", "STG04_WORKER_RECORD",
           "STG04_PARENT_PID", "STG04_PARENT_START", "STG04_SHIM_HOLD"}
CHECKOUT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__)))))

_BOUND = {}                 # the bound environment of the admitted run in this process


class EnvError(ValueError):
    pass


def effective(home, tmp, launcher, interpreter, library_path=(), mca=None):
    """The environment for a run: `home` and `tmp` its own directories (absolute), `launcher`
    and `interpreter` verified absolute executables, `library_path` the approved directories,
    `mca` the approved {OMPI_MCA_name: value}."""
    for p in (home, tmp, launcher, interpreter):
        if not (isinstance(p, str) and os.path.isabs(p)):
            raise EnvError(f"{p!r} is not an absolute path")
    env = dict(FIXED)
    dirs = []
    for d in (os.path.dirname(launcher), os.path.dirname(interpreter), "/usr/bin", "/bin"):
        if d not in dirs:
            dirs.append(d)
    env.update(PATH=":".join(dirs), HOME=home, TMPDIR=tmp, PYTHONPATH=CHECKOUT)
    lp = list(library_path or ())
    if not all(isinstance(d, str) and os.path.isabs(d) and ":" not in d for d in lp):
        raise EnvError("the library path must be approved absolute directories")
    if lp:
        env["LD_LIBRARY_PATH"] = ":".join(lp)
    for k, v in (mca or {}).items():
        if not (isinstance(k, str) and k.startswith("OMPI_MCA_") and len(k) > 9 and isinstance(v, str)):
            raise EnvError(f"{k!r} is not an approved MPI setting")
        env[k] = v
    return env


def bind(env):
    """The admitted run's environment, for every launch in this process."""
    _BOUND.clear()
    _BOUND.update(env)


def unbind():
    _BOUND.clear()


def default():
    """The environment for a launch outside an admitted run (fixtures and unit tests): the same
    fixed values and verified paths, with the system's temporary directory; never ambient."""
    import sys
    import tempfile
    t = tempfile.gettempdir()
    return effective(t, t, "/usr/bin/env", os.path.realpath(sys.executable))


def for_launch(markers):
    """The bound environment (or the default) plus the controller's markers, checked."""
    extra = set(markers) - MARKERS
    if extra:
        raise EnvError(f"{sorted(extra)} are not controller markers")
    base = dict(_BOUND) if _BOUND else default()
    if set(markers) & set(base):
        raise EnvError("a marker would override the bound environment")
    return dict(base, **{k: str(v) for k, v in markers.items()})


def problems(env, bound):
    """What differs between a launch's environment and the bound one (markers aside)."""
    have = {k: v for k, v in env.items() if k not in MARKERS}
    out = sorted(k for k in set(have) | set(bound) if have.get(k) != bound.get(k))
    return [f"the launch environment differs in {out}"] if out else []
