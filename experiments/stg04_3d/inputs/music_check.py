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
significant digits: main.cc:503-508, 1423).

In MUSIC's 2LPT branch (the run's configuration) the gas density is the linear field written
before any 2LPT term (main.cc:1240-1255); the velocities and displacements carry the 2LPT term.
So the run's own 64^3 ICs are checked for the gas density, and a second MUSIC run of the same box,
seed and noise with use_2LPT = no gives the linear velocities and displacements, checked for gas
and dark matter. The difference between the run's 2LPT fields and the linear ones is reported,
not gated: it is the 2LPT term itself.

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


def music_field(noise, box, transfer, pnorm, nspec, kind, comp=0, vfact=1.0):
    """A field as MUSIC computes it on a unigrid box, before Enzo's unit factors: "density",
    "displacement" (grad of the inverse Laplacian) or "velocity" (that times vfact)."""
    d = music_density_modes(noise, box, transfer, pnorm, nspec)
    if kind == "density":
        return np.fft.irfftn(d, s=noise.shape, axes=(0, 1, 2))
    # each step as MUSIC takes it, through real space: the field, the potential, its gradient
    n = noise.shape[0]
    f = np.fft.irfftn(d, s=noise.shape, axes=(0, 1, 2))
    nx, ny, nz = _n_grid(n)
    nx, ny = np.where(nx == -n // 2, n // 2, nx), np.where(ny == -n // 2, n // 2, ny)  # MUSIC's sign
    kvec = 2 * math.pi * np.stack([nx, ny, nz])
    k2 = (kvec ** 2).sum(axis=0)
    with np.errstate(divide="ignore", invalid="ignore"):
        uk = np.where(k2 > 0, np.fft.rfftn(f) / k2, 0.0)
    u = np.fft.irfftn(uk, s=noise.shape, axes=(0, 1, 2))
    g = np.fft.irfftn(1j * kvec[comp] * np.fft.rfftn(u), s=noise.shape, axes=(0, 1, 2))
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


def check_b(noise, table, log, fields, linear=True, offsets=None, rtol=TOL_B):
    """Each of MUSIC's Enzo fields against its replication. `fields`: {name: array as read
    from the Enzo file (z, y, x)}, names as MUSIC writes them (GridDensity, GridVelocities_x,
    ParticleDisplacements_y, ...). With linear False (the 2LPT run) only GridDensity is gated.
    `offsets`: a uniform offset to remove first (the gas's v_bc boost on GridVelocities_x)."""
    box = float(log["setup/boxlength"])
    z0 = float(log["setup/zstart"])
    pnorm, vfact = float(log["cosmology/pnorm"]), float(log["cosmology/vfact"])
    nspec = float(log["cosmology/nspec"])
    om, ob = float(log["cosmology/Omega_m"]), float(log["cosmology/Omega_b"])
    vunit = 1.0 / (1.225e2 * math.sqrt(om / (1.0 / (1.0 + z0))))
    offsets = offsets or {}
    out = {}
    for name, arr in sorted(fields.items()):
        base, _, axis = name.partition("_")
        if base not in FIELD_TYPE:
            raise ValueError(f"unknown field {name}")
        if not linear and base != "GridDensity":
            continue
        tr = MusicTransfer(table, FIELD_TYPE[base])
        got = enzo_to_music(arr) - offsets.get(name, 0.0)
        if base == "GridDensity":
            got = got / (ob / om) - 1.0
            exp = music_field(noise, box, tr, pnorm, nspec, "density")
        else:
            comp = "xyz".index(axis)
            if base == "ParticleDisplacements":
                exp = music_field(noise, box, tr, pnorm, nspec, "displacement", comp)
            else:
                exp = music_field(noise, box, tr, pnorm, nspec, "velocity", comp, vfact) * vunit
        ok, worst = compare_fields(got, exp, rtol, skip_nyquist=base != "GridDensity")
        out[name] = {"ok": ok, "worst": worst}
    ok = bool(out) and all(v["ok"] for v in out.values())
    return {"verdict": ok, "why": "every field matches MUSIC's own noise, transfer and "
            "normalization to round-off" if ok else "a field differs from MUSIC's replication",
            "fields": out, "linear": linear}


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
