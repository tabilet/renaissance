"""T1's IC checks (a) and (b) against what CAMB and MUSIC actually do (plan section 4, T1; run
sheet t1.md; Peter, 2026-12-20 09:59 UTC: "Write the checks").

Check (a): the transfer table as written to disk, read back here with NumPy alone (not through
`ic_pipeline`, which wrote it), gives sigma_8 at the table's redshift and P(k) that agree with
CAMB's own (its sigma_8 and its matter power at that redshift) to 0.5%. The table's total-matter
column is turned into P(k) with CAMB's convention for its transfer functions (unit primordial
curvature, divided by k^2, k in 1/Mpc):

    P(k) [Mpc^3] = 2 pi^2 / k^3 * A_s (k / k_pivot)^(n_s - 1) * (k^2 T(k))^2,

times h^3 for (Mpc/h)^3. If that convention were wrong the check fails on yixin and is reported;
it is not tuned to pass.

Check (b): on the 64^3 test box, MUSIC's realized fields against its own stored white noise,
its own transfer interpolation and its own normalization, mode by mode, to round-off. This
replicates MUSIC v2 at e66441e for a unigrid box (levelmin = levelmax), read in its source:

- noise: `wnoise_%04d.bin`, the values MUSIC loads for the convolution, x the slowest index
  (plugins/random_music.cc:365-396, 505-560);
- convolution (convolution_kernel.cc:32-150): delta_k = noise_k * fftnorm * K(k), fftnorm =
  (2 pi)^1.5 / L^1.5 / N^1.5 with FFTW's unnormalized transforms, the k = 0 mode replaced by the
  mean and then removed by normalize_density (densities.cc:441-470), so the field has zero mean;
  K(k) = sqrt(pnorm) k^(n_s/2) T(k), k = 2 pi |n| / L in h/Mpc (transfer_function.hh:231-234);
- T(k): the CAMB table's columns as MUSIC's camb_file plugin reads them (cdm, baryon, total,
  v_cdm, v_baryon), a natural cubic spline (gsl_interp_cspline) of log10 T against log10 k,
  constant below the table, linear in log-log above it, and linear (not log) for the baryon
  columns if any baryon value is negative (plugins/transfer_camb.cc:60-140, 183-200, 224-320);
- unigrid Poisson and gradient in k-space (main.cc:575-588 switches unigrid to fft_poisson;
  poisson.cc:440-640): u_k = f_k / (2 pi n)^2 and (grad u)_k = i 2 pi n_dir u_k, box length 1;
- velocities times MUSIC's vfact (main.cc:483, 790, 861); the CAMB plugin's transfer is not in
  velocity units, so vfact is not reset (main.cc:494-498);
- Enzo's files (plugins/output_enzo.cc:191-263, 551-598): array (z, y, x) on disk; GridDensity =
  (1 + delta_b) Omega_b / Omega_m; velocities times 1 / (122.5 sqrt(Omega_m / a_start)); particle
  displacements as computed.

pnorm and vfact are MUSIC's own, read from its log (`<config>_log.txt`, written with 12
significant digits: main.cc:503-508, 1423), and are checked separately against the declared
cosmology (`check_normalization`: sigma_8 over the table's own sigma and the LCDM growth factor,
f a H / h), as is every declared key of the log against the configuration written
(`check_declared`), so an echoed factor cannot make the field check pass by itself. The field
check compares every mode but k = 0 to 10^-9, and the means separately: the gas density's is
Omega_b / Omega_m of the declared cosmology, the velocities' and displacements' zero. MUSIC's
gradient zeroes the Nyquist index along its direction (poisson.cc:619-624), which leaves the data
Hermitian, so nothing else is left out.

In MUSIC's 2LPT branch (the run's configuration, main.cc:944-1240) the gas density is the linear
field written before any 2LPT term; the velocities and the displacements carry it: on a unigrid box
the 2LPT source is the finite-difference stencil of compute_2LPT_source (perturbation_theory.cc:
316-410, h = N, mean removed; kspace2LPT is false in unigrid, main.cc:577-582), solved with the
same spectral Poisson, and added to the 1LPT potential times 6/7 for velocities (vfac2lpt = 1) and
3/7 for displacements. That branch is replicated and gated on the run's own ICs, every field; a
second MUSIC run of the same box, seed and noise with use_2LPT = no is gated against the 1LPT
branch as a control, and the difference between the two runs is reported. The dark matter is
checked through its displacement, derived from the CDM density: MUSIC's Enzo output writes no dark
matter density (write_dm_density writes the masks and parameters).

Written here and tested on synthetic noise and tables; run only on yixin in T1."""
import math
import re

import numpy as np

PRIMORDIAL = {"A_s": 2.10e-9, "n_s": 0.965, "pivot_mpc": 0.05}
TOL_A = 5e-3
TOL_B = 1e-9

# columns of the 13-column CAMB table, as MUSIC's camb_file plugin reads them
COL = {"k": 0, "cdm": 1, "baryon": 2, "total": 6, "v_cdm": 10, "v_baryon": 11}
# MUSIC's transfer types for each field it writes in the Enzo files
FIELD_TYPE = {"GridDensity": "baryon", "GridVelocities": "v_baryon",
              "ParticleVelocities": "v_cdm", "ParticleDisplacements": "cdm"}


# ---------------------------------------------------------------------------------- check (a)

def read_table(path):
    """The 13-column table as written, by NumPy alone."""
    t = np.loadtxt(path, comments="#")
    if t.ndim != 2 or t.shape[1] != 13:
        raise ValueError(f"{path}: expected 13 columns, found {t.shape}")
    if np.any(np.diff(t[:, 0]) <= 0) or np.any(t[:, 0] <= 0):
        raise ValueError(f"{path}: k must be positive and increasing")
    return t


def power_from_table(table, h, primordial=PRIMORDIAL):
    """P(k) in (Mpc/h)^3 at the table's k (h/Mpc) from its total-matter column."""
    kh = table[:, 0]
    k = kh * h
    T = table[:, COL["total"]]
    pr = primordial["A_s"] * (k / primordial["pivot_mpc"]) ** (primordial["n_s"] - 1)
    return kh, 2 * math.pi ** 2 / k ** 3 * pr * (k ** 2 * T) ** 2 * h ** 3


def sigma_r(kh, pk, R=8.0, n=20000):
    """sigma(R) for a top hat of radius R Mpc/h, by the trapezoid rule on a fine log grid,
    with P interpolated in log-log inside the table."""
    lk = np.linspace(math.log(kh[0]), math.log(kh[-1]), n)
    k = np.exp(lk)
    p = np.exp(np.interp(lk, np.log(kh), np.log(pk)))
    x = k * R
    w = 3 * (np.sin(x) - x * np.cos(x)) / x ** 3
    integrand = k ** 3 * p * w ** 2 / (2 * math.pi ** 2)
    return math.sqrt(float(np.sum(0.5 * (integrand[1:] + integrand[:-1]) * np.diff(lk))))


def check_a(table_path, h, camb_sigma8_z, camb_k_h, camb_pk, tol=TOL_A):
    """sigma_8 at the table's redshift and P(k) on CAMB's own k grid, from the written table,
    against CAMB's own values at that redshift (camb_outputs' "check_a")."""
    t = read_table(table_path)
    kh, pk = power_from_table(t, h)
    s8 = sigma_r(kh, pk)
    ck, cp = np.asarray(camb_k_h, float), np.asarray(camb_pk, float)
    inside = (ck >= kh[0]) & (ck <= kh[-1])
    if inside.sum() < 10:
        return {"verdict": False, "why": "fewer than 10 of CAMB's k inside the table"}
    mine = np.exp(np.interp(np.log(ck[inside]), np.log(kh), np.log(pk)))
    rel_pk = np.abs(mine / cp[inside] - 1)
    rel_s8 = abs(s8 / camb_sigma8_z - 1)
    ok = bool(rel_s8 <= tol and float(rel_pk.max()) <= tol)
    return {"verdict": ok, "why": "sigma_8 and P(k) from the table agree with CAMB within 0.5%"
            if ok else "the table's sigma_8 or P(k) differs from CAMB's by more than 0.5%",
            "sigma8_table": s8, "sigma8_camb": float(camb_sigma8_z), "rel_sigma8": rel_s8,
            "worst_rel_pk": float(rel_pk.max()), "worst_k_h": float(ck[inside][np.argmax(rel_pk)]),
            "n_k": int(inside.sum())}


# ---------------------------------------------------------------------------------- check (b)

def _natural_spline(x, y):
    """Second derivatives of a natural cubic spline (gsl_interp_cspline)."""
    n = len(x)
    h = np.diff(x)
    a = np.zeros((n, n))
    r = np.zeros(n)
    a[0, 0] = a[-1, -1] = 1.0
    for i in range(1, n - 1):
        a[i, i - 1] = h[i - 1]
        a[i, i] = 2 * (h[i - 1] + h[i])
        a[i, i + 1] = h[i]
        r[i] = 6 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    return np.linalg.solve(a, r)


def _spline_eval(x, y, m, q):
    i = np.clip(np.searchsorted(x, q) - 1, 0, len(x) - 2)
    h = x[i + 1] - x[i]
    t1, t2 = x[i + 1] - q, q - x[i]
    return (m[i] * t1 ** 3 + m[i + 1] * t2 ** 3) / (6 * h) + (y[i] / h - m[i] * h / 6) * t1 \
        + (y[i + 1] / h - m[i + 1] * h / 6) * t2


class MusicTransfer:
    """T(k) for one MUSIC type, interpolated as plugins/transfer_camb.cc does."""

    def __init__(self, table, kind):
        t = np.asarray(table, float)
        self.lk = np.log10(t[:, COL["k"]])
        self.kmin, self.kmax = float(t[0, 0]), float(t[-1, 0])
        lin_baryon = bool(np.any(t[:, COL["baryon"]] < 0) or np.any(t[:, COL["v_baryon"]] < 0))
        self.linear = kind in ("baryon", "v_baryon") and lin_baryon
        v = t[:, COL[kind]]
        if not self.linear and np.any(v <= 0):
            raise ValueError(f"MUSIC takes log10 of the {kind} column, which is not positive")
        self.v = v if self.linear else np.log10(v)
        self.m = _natural_spline(self.lk, self.v)

    def __call__(self, k):
        k = np.asarray(k, float)
        out = np.empty_like(k)
        lo, hi = k < self.kmin, k > self.kmax
        mid = ~(lo | hi)
        q = np.log10(np.where(mid, k, self.kmin))
        s = _spline_eval(self.lk, self.v, self.m, q)
        out[mid] = s[mid] if self.linear else 10.0 ** s[mid]
        out[lo] = self.v[0] if self.linear else 10.0 ** self.v[0]
        if hi.any():
            slope = (self.v[-1] - self.v[-2]) / (self.lk[-1] - self.lk[-2])
            e = slope * (np.log10(k[hi]) - self.lk[-1]) + self.v[-1]
            out[hi] = np.maximum(e, 1e-30) if self.linear else 10.0 ** e
        return out


def read_music_log(path):
    """MUSIC's configuration as it dumped it at the end of its log (config_file.hh:302-311):
    "section/key = value", the last occurrence of each key.
    The unigrid box is not shifted (main.cc:448 sets setup/no_shift = yes when levelmin =
    levelmax; mesh.hh:1382-1391 would otherwise move the box by whole cells, which this
    replication leaves out), so a log that reports a shift is refused."""
    out = {}
    pat = re.compile(r"([A-Za-z_]\w*/[\w\[\]]+)\s*=\s*(\S+)\s*$")
    with open(path) as f:
        for line in f:
            if "Domain will be shifted" in line:
                raise ValueError(f"{path}: MUSIC shifted the box, which check (b) does not model")
            m = pat.search(line)
            if m:
                out[m.group(1)] = m.group(2)
    for k in ("cosmology/pnorm", "cosmology/vfact", "cosmology/nspec", "setup/boxlength",
              "setup/zstart", "cosmology/Omega_m", "cosmology/Omega_b"):
        if k not in out:
            raise ValueError(f"{path}: MUSIC's log lacks {k}")
    if out.get("setup/no_shift") != "yes":
        raise ValueError(f"{path}: MUSIC's log does not show setup/no_shift = yes")
    return out


def _n_grid(n):
    i = np.fft.fftfreq(n, d=1.0 / n)
    kz = np.arange(n // 2 + 1, dtype=float)
    nx, ny, nz = np.meshgrid(i, i, kz, indexing="ij")
    return nx, ny, nz


def music_density_modes(noise, box, transfer, pnorm, nspec):
    """MUSIC's convolved field in rfft layout, numpy-normalized, mean zero."""
    n = noise.shape[0]
    nx, ny, nz = _n_grid(n)
    nn = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    kk = 2 * math.pi / box * nn
    with np.errstate(divide="ignore"):
        K = math.sqrt(pnorm) * np.where(nn > 0, kk, 1.0) ** (0.5 * nspec) * transfer(np.where(nn > 0, kk, transfer.kmin))
    fftnorm = (2 * math.pi) ** 1.5 / box ** 1.5 / n ** 1.5
    d = np.fft.rfftn(noise) * K * fftnorm * n ** 3      # FFTW's c2r adds the factor n^3
    d.flat[0] = 0.0
    return d


_AX = (0, 1, 2)


def _real(fk, shape):
    return np.fft.irfftn(fk, s=shape, axes=_AX)


def _kvec(n):
    """MUSIC's wave numbers, 2 pi times the index, with +n/2 at the Nyquist index (poisson.cc:
    "if (ii > nx / 2) ii -= nx")."""
    nx, ny, nz = _n_grid(n)
    nx, ny = np.where(nx == -n // 2, n // 2, nx), np.where(ny == -n // 2, n // 2, ny)
    return 2 * math.pi * np.stack([nx, ny, nz])


def music_solve(f):
    """fft_poisson_plugin::solve (poisson.cc:426-559): u_k = f_k / k^2, k = 0 removed."""
    k = _kvec(f.shape[0])
    k2 = (k ** 2).sum(axis=0)
    with np.errstate(divide="ignore", invalid="ignore"):
        uk = np.where(k2 > 0, np.fft.rfftn(f) / k2, 0.0)
    return _real(uk, f.shape)


def music_gradient(u, comp):
    """fft_poisson_plugin::gradient (poisson.cc:561-640): (i k_dir u)_k, with the Nyquist index
    along dir and k = 0 set to zero, which leaves the data Hermitian."""
    n = u.shape[0]
    k = _kvec(n)
    gk = 1j * k[comp] * np.fft.rfftn(u)
    idx = [np.arange(n)[:, None, None], np.arange(n)[None, :, None], np.arange(n // 2 + 1)[None, None, :]]
    gk = np.where(np.broadcast_to(idx[comp] == n // 2, gk.shape), 0.0, gk)
    gk.flat[0] = 0.0
    return _real(gk, u.shape)


def _sh(u, d):
    """u at (i + d0, j + d1, k + d2), periodic (MUSIC's ACC with the solver's periodic ghosts)."""
    return np.roll(u, tuple(-x for x in d), axis=_AX)


def music_2lpt_source(u, order=6):
    """compute_2LPT_source (perturbation_theory.cc:316-410) on a unigrid box: the finite-
    difference second derivatives of the 1LPT potential (h = N, box length 1; orders 4 and 6 use
    the same stencil), sum over i < j of D_ii D_jj - D_ij^2, mean removed."""
    n = u.shape[0]
    h2 = float(n) ** 2
    e = np.eye(3, dtype=int)

    def A(*terms):
        out = 0.0
        for c, d in terms:
            out = out + c * _sh(u, d)
        return out
    D = [[None] * 3 for _ in range(3)]
    for a in range(3):
        s = lambda m: tuple(m * e[a])
        if order == 2:
            D[a][a] = A((1, s(-2)), (-2, s(0)), (1, s(2))) * (0.25 * h2)
        elif order in (4, 6):
            D[a][a] = A((1, s(-4)), (1, s(4)), (-16, s(-3)), (-16, s(3)), (64, s(-2)), (64, s(2)),
                        (16, s(-1)), (16, s(1)), (-130, s(0))) * (h2 / 144.0)
        else:
            raise ValueError("MUSIC's 2LPT source takes order 2, 4 or 6")
    for a, b in ((0, 1), (0, 2), (1, 2)):
        p = lambda x, y: tuple(x * e[a] + y * e[b])
        cross = lambda x, y: A((1, p(-x, -y)), (-1, p(-x, y)), (-1, p(x, -y)), (1, p(x, y)))
        if order == 2:
            D[a][b] = cross(1, 1) * (0.25 * h2)
        else:
            # MUSIC's mixed stencil: 64 (+-1, +-1) - 8 [(+-2, +-1) and (+-1, +-2)] + (+-2, +-2)
            m21 = A((1, p(-2, -1)), (-1, p(2, -1)), (-1, p(-2, 1)), (1, p(2, 1)))
            m12 = A((1, p(-1, -2)), (-1, p(-1, 2)), (-1, p(1, -2)), (1, p(1, 2)))
            D[a][b] = (64 * cross(1, 1) - 8 * (m21 + m12) + cross(2, 2)) * (h2 / 144.0)
        D[b][a] = D[a][b]
    src = (D[0][0] * D[1][1] - D[0][1] ** 2 + D[0][0] * D[2][2] - D[0][2] ** 2
           + D[1][1] * D[2][2] - D[1][2] ** 2)
    return src - src.mean()


def music_field(noise, box, transfer, pnorm, nspec, kind, comp=0, vfact=1.0, lpt2=False,
                grad_order=6):
    """A field as MUSIC computes it on a unigrid box, before Enzo's unit factors: "density",
    "displacement" (the gradient of the potential) or "velocity" (that times vfact). With lpt2,
    the 2LPT branch (main.cc:944-1240): the potential u1 + c u2, u2 solving the 2LPT source of
    u1, c = 6/7 for velocities (vfac2lpt = 1, the CAMB plugin's transfer not being in velocity
    units) and 3/7 for the dark matter displacements."""
    d = music_density_modes(noise, box, transfer, pnorm, nspec)
    f = _real(d, noise.shape)
    if kind == "density":
        return f
    u = music_solve(f)
    if lpt2:
        u = u + (6.0 / 7.0 if kind == "velocity" else 3.0 / 7.0) * music_solve(
            music_2lpt_source(u, grad_order))
    g = music_gradient(u, comp)
    return g * (vfact if kind == "velocity" else 1.0)


def enzo_to_music(a):
    """An Enzo IC dataset (z, y, x) as MUSIC's (x, y, z) array."""
    return np.ascontiguousarray(np.asarray(a, float).transpose(2, 1, 0))


def _nyquist(n):
    nx, ny, nz = _n_grid(n)
    return (np.abs(nx) == n // 2) | (np.abs(ny) == n // 2) | (nz == n // 2)


def compare_fields(got, exp, rtol=TOL_B, skip_nyquist=False):
    """Mode by mode: the largest difference over modes with non-negligible amplitude, relative
    to that mode, and any power where none is expected, relative to the rms amplitude. With
    skip_nyquist the Nyquist planes are left out: there a gradient's k-space data are not
    Hermitian, and what FFTW's and NumPy's inverse transforms make of them may differ."""
    gk, ek = np.fft.rfftn(got), np.fft.rfftn(exp)
    gk.flat[0] = ek.flat[0] = 0.0
    if skip_nyquist:
        nyq = _nyquist(got.shape[0])
        gk[nyq] = ek[nyq] = 0.0
    amp = np.abs(ek)
    sel = amp > 1e-9 * amp.max() if amp.max() > 0 else np.zeros_like(amp, bool)
    worst = float(np.max(np.abs(gk[sel] - ek[sel]) / amp[sel])) if sel.any() else math.inf
    off = ~sel
    off.flat[0] = False
    ref = float(np.sqrt(np.mean(amp[sel] ** 2))) if sel.any() else 1e-300
    if off.any():
        worst = max(worst, float(np.max(np.abs(gk[off]))) / ref)
    return worst <= rtol, worst


def check_b(noise, table, log, fields, linear=True, offsets=None, rtol=TOL_B, declared=None):
    """Each of MUSIC's Enzo fields against its replication, every mode but k = 0, and its mean
    against the expected one. `fields`: {name: array as read from the Enzo file (z, y, x)},
    names as MUSIC writes them (GridDensity, GridVelocities_x, ParticleDisplacements_y, ...).
    linear: the use_2LPT = no run; otherwise the 2LPT branch is replicated, every field gated.
    `offsets`: a uniform offset to remove first (none before the streaming boost). `declared`:
    the cosmology the configuration declared (Omega_m, Omega_b), for the gas density's mean,
    which must be Omega_b / Omega_m whatever the log echoes; the velocity and displacement means
    must be zero (no counter mode: setup/zero_zoom_velocity is off)."""
    box = float(log["setup/boxlength"])
    z0 = float(log["setup/zstart"])
    pnorm, vfact = float(log["cosmology/pnorm"]), float(log["cosmology/vfact"])
    nspec = float(log["cosmology/nspec"])
    om, ob = float(log["cosmology/Omega_m"]), float(log["cosmology/Omega_b"])
    grad_order = int(log.get("poisson/grad_order", "4"))
    dom, dob = (float(declared["Omega_m"]), float(declared["Omega_b"])) if declared else (om, ob)
    vunit = 1.0 / (1.225e2 * math.sqrt(om / (1.0 / (1.0 + z0))))
    offsets = offsets or {}
    out = {}
    for name, arr in sorted(fields.items()):
        base, _, axis = name.partition("_")
        if base not in FIELD_TYPE:
            raise ValueError(f"unknown field {name}")
        tr = MusicTransfer(table, FIELD_TYPE[base])
        got = enzo_to_music(arr) - offsets.get(name, 0.0)
        if base == "GridDensity":
            mean_ok = abs(float(got.mean()) / (dob / dom) - 1.0) <= rtol
            mean = float(got.mean())
            got = got / (ob / om) - 1.0
            exp = music_field(noise, box, tr, pnorm, nspec, "density")
        else:
            comp = "xyz".index(axis)
            kind = "displacement" if base == "ParticleDisplacements" else "velocity"
            exp = music_field(noise, box, tr, pnorm, nspec, kind, comp, vfact, lpt2=not linear,
                              grad_order=grad_order)
            if kind == "velocity":
                exp = exp * vunit
            mean = float(got.mean())
            mean_ok = abs(mean) <= rtol * float(np.sqrt(np.mean(exp ** 2)))
        ok, worst = compare_fields(got, exp, rtol)
        out[name] = {"ok": bool(ok and mean_ok), "worst": worst, "mean": mean, "mean_ok": mean_ok}
    ok = bool(out) and all(v["ok"] for v in out.values())
    return {"verdict": ok, "why": "every field matches MUSIC's own noise, transfer, normalization "
            "and branch to round-off, with the expected means" if ok
            else "a field differs from MUSIC's replication or has the wrong mean",
            "fields": out, "linear": linear}


def declared_config(conf_text):
    """The configuration as written ("[section]" then "key = value"), keyed "section/key"."""
    out, sec = {}, ""
    for line in conf_text.splitlines():
        line = line.split("#", 1)[0].strip()
        if line.startswith("[") and line.endswith("]"):
            sec = line[1:-1].strip()
        elif "=" in line:
            k, v = (s.strip() for s in line.split("=", 1))
            out[f"{sec}/{k}"] = v
    return out


def check_declared(log, conf_text, keys=None):
    """MUSIC's log against the configuration written for it, key by key (numbers compared as
    numbers): what MUSIC ran is what was asked."""
    want = declared_config(conf_text)
    keys = keys or [k for k in want if k in DECLARED_KEYS]
    bad = {}
    for k in keys:
        a, b = want.get(k), log.get(k)
        try:
            same = a is not None and b is not None and float(a) == float(b)
        except ValueError:
            same = a == b
        if not same:
            bad[k] = {"written": a, "log": b}
    return {"verdict": not bad and bool(keys), "why": "MUSIC's log shows the configuration written"
            if not bad else "MUSIC's log differs from the configuration written", "differs": bad,
            "keys": sorted(keys)}


DECLARED_KEYS = {"setup/boxlength", "setup/zstart", "setup/levelmin", "setup/levelmax",
                 "setup/baryons", "setup/use_2LPT", "setup/use_LLA", "cosmology/Omega_m",
                 "cosmology/Omega_b", "cosmology/Omega_L", "cosmology/H0", "cosmology/sigma_8",
                 "cosmology/nspec", "cosmology/transfer", "cosmology/transfer_file",
                 "poisson/grad_order"}


def _gl(fn, a, b, n=200):
    x, w = np.polynomial.legendre.leggauss(n)
    t = 0.5 * (b - a) * x + 0.5 * (b + a)
    return 0.5 * (b - a) * float(np.sum(w * fn(t)))


def lcdm_growth(a, om):
    """D+(a) / D+(1) and f = dln D+ / dln a for flat LCDM with no radiation (MUSIC's default,
    cosmology_parameters.hh: ZeroRadiation, and Omega_DE = 1 - Omega_m), from the growing-mode
    integral D ~ E(a) int_0^a da' / (a' E)^3 (a = t^2 in the integral), not from MUSIC's ODE."""
    E = lambda x: np.sqrt(om * x ** -3 + (1 - om))
    I = lambda x: _gl(lambda t: 2 * t / (t * t * E(t * t)) ** 3, 0.0, math.sqrt(x))
    Ia, I1 = I(a), I(1.0)
    D = float(E(a) * Ia / (E(1.0) * I1))
    f = float(-1.5 * om * a ** -3 / E(a) ** 2 + 1.0 / (a * a * E(a) ** 3 * Ia))
    return D, f


def expected_normalization(table, declared, n=400000):
    """pnorm and vfact from the declared cosmology and the table, written here from MUSIC's
    definitions (cosmology_calculator.hh: pnorm = (sigma_8 / sigma_raw)^2 D+(a_start)^2,
    sigma_raw^2 = 4 pi int k^2 W(8k)^2 k^n_s T_matter(k)^2 dk over the table; vfact = f a H(a)/h
    with H in km/s/Mpc), to compare with the values MUSIC's log echoes."""
    om, h = float(declared["cosmology/Omega_m"]), float(declared["cosmology/H0"]) / 100.0
    s8, ns = float(declared["cosmology/sigma_8"]), float(declared["cosmology/nspec"])
    a = 1.0 / (1.0 + float(declared["setup/zstart"]))
    tr = MusicTransfer(table, "total")
    lk = np.linspace(math.log(tr.kmin), math.log(tr.kmax), n)
    k = np.exp(lk)
    x = 8.0 * k
    w = np.where(x < 1e-3, 1 - 0.1 * x * x, 3 * (np.sin(x) - x * np.cos(x)) / np.maximum(x, 1e-300) ** 3)
    g = k ** 3 * w * w * k ** ns * tr(k) ** 2
    sig2 = 4 * math.pi * float(np.sum(0.5 * (g[1:] + g[:-1]) * np.diff(lk)))
    D, f = lcdm_growth(a, om)
    H = 100.0 * h * math.sqrt(om * a ** -3 + (1 - om))
    return {"pnorm": s8 * s8 / sig2 * D * D, "vfact": f * a * H / h, "D_start": D, "f_start": f}


def check_normalization(table, log, conf_text, rtol=1e-5):
    """MUSIC's pnorm and vfact (its log) against expected_normalization from the configuration
    written, so a wrong echo cannot make check (b) pass by itself."""
    exp = expected_normalization(table, declared_config(conf_text))
    got = {"pnorm": float(log["cosmology/pnorm"]), "vfact": float(log["cosmology/vfact"])}
    rel = {k: abs(got[k] / exp[k] - 1) for k in got}
    ok = all(v <= rtol for v in rel.values())
    return {"verdict": ok, "why": "pnorm and vfact agree with the declared cosmology" if ok else
            "MUSIC's pnorm or vfact differs from the declared cosmology", "log": got,
            "expected": exp, "rel": rel}


def second_order_share(fields_2lpt, fields_linear, offsets=None):
    """Reported only: the rms of the 2LPT run's field minus the linear run's, over the linear
    field's rms, per velocity or displacement field."""
    offsets = offsets or {}
    out = {}
    for name in sorted(set(fields_2lpt) & set(fields_linear)):
        if name == "GridDensity":
            continue
        a = np.asarray(fields_2lpt[name], float) - offsets.get(name, 0.0)
        b = np.asarray(fields_linear[name], float) - offsets.get(name, 0.0)
        rb = float(np.sqrt(np.mean((b - b.mean()) ** 2)))
        out[name] = float(np.sqrt(np.mean((a - b) ** 2))) / rb if rb > 0 else math.inf
    return out
