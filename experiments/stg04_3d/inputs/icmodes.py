"""T1's IC check (b), the comparison script (prep plan §3.2): the realized density field
compared mode by mode against the generator's own white-noise phases times its transfer and
grid window, not against ensemble power. Tested here on a synthetic field built from known
phases."""
import numpy as np


def kgrid(n, box):
    k1 = 2 * np.pi * np.fft.fftfreq(n, d=box / n)
    kx, ky, kz = np.meshgrid(k1, k1, k1[: n // 2 + 1], indexing="ij")
    return np.sqrt(kx ** 2 + ky ** 2 + kz ** 2)


def expected_modes(noise, box, transfer, window):
    """delta_k = noise_k T(k) W(k) for a real white-noise field `noise`."""
    n = noise.shape[0]
    k = kgrid(n, box)
    out = np.fft.rfftn(noise) * transfer(k) * window(k)
    out.flat[0] = 0.0
    return out


def compare_modes(field, noise, box, transfer, window, rtol=1e-6):
    """Largest relative difference over modes with non-negligible amplitude; ok if below rtol."""
    exp = expected_modes(noise, box, transfer, window)
    got = np.fft.rfftn(field)
    got.flat[0] = 0.0
    amp = np.abs(exp)
    sel = amp > 1e-12 * amp.max()
    worst = float(np.max(np.abs(got[sel] - exp[sel]) / amp[sel]))
    worst = max(worst, _forbidden(got, sel, amp))
    return worst <= rtol, worst


def _forbidden(got, sel, amp):
    """Power where none is expected (the k = 0 mode aside), relative to the expected modes'
    rms amplitude: a forbidden mode cannot pass unchecked (Dots, b31a858 item 7)."""
    off = ~sel
    off.flat[0] = False
    if not off.any():
        return 0.0
    ref = float(np.sqrt(np.mean(amp[sel] ** 2))) if sel.any() else 1e-300
    return float(np.max(np.abs(got[off]))) / max(ref, 1e-300)


def realize(noise, box, transfer, window):
    return np.fft.irfftn(expected_modes(noise, box, transfer, window), s=noise.shape, axes=(0, 1, 2))


def kvectors(n, box):
    k1 = 2 * np.pi * np.fft.fftfreq(n, d=box / n)
    kz = 2 * np.pi * np.fft.rfftfreq(n, d=box / n)
    return np.meshgrid(k1, k1, kz, indexing="ij")


def expected_velocity_modes(noise, box, transfer_v, window, faH):
    """Linear velocity modes of one species (Dots, 0054989 item 10): v_k = i (f a H) (k_vec / k^2)
    delta_k^v, with delta_k^v = noise_k T_v(k) W(k) built from the species' own velocity
    transfer column (gas and DM differ, so each is checked on its own). Returns the three
    component arrays in rfft layout."""
    n = noise.shape[0]
    kx, ky, kz = kvectors(n, box)
    k2 = kx ** 2 + ky ** 2 + kz ** 2
    k = np.sqrt(k2)
    d = np.fft.rfftn(noise) * transfer_v(k) * window(k)
    kn = np.pi * n / box
    nyq = np.isclose(np.abs(kx), kn) | np.isclose(np.abs(ky), kn) | np.isclose(kz, kn)
    with np.errstate(divide="ignore", invalid="ignore"):
        # Nyquist planes carry no velocity: an imaginary mode there has no real field
        out = [np.where((k2 > 0) & ~nyq, 1j * faH * ki / k2 * d, 0.0) for ki in (kx, ky, kz)]
    return out


def compare_velocity_modes(vel, noise, box, transfer_v, window, faH, offset=(0.0, 0.0, 0.0), rtol=1e-6):
    """Each velocity component of one species against its expected modes; a uniform offset
    (the gas's v_bc boost) is removed first. vel: (3, n, n, n). Returns (ok, worst)."""
    exp = expected_velocity_modes(noise, box, transfer_v, window, faH)
    worst = 0.0
    for c in range(3):
        v = np.asarray(vel[c], float)
        # the uniform part is the boost: its mean must be the stated offset
        scale = max(abs(offset[c]), float(np.sqrt(np.mean((v - v.mean()) ** 2))), 1e-300)
        worst = max(worst, abs(float(v.mean()) - offset[c]) / scale)
        got = np.fft.rfftn(v - offset[c])
        got.flat[0] = 0.0
        amp = np.abs(exp[c])
        sel = amp > 1e-12 * max(amp.max(), 1e-300)
        if sel.any():
            worst = max(worst, float(np.max(np.abs(got[sel] - exp[c][sel]) / amp[sel])))
        worst = max(worst, _forbidden(got, sel, amp))
    return worst <= rtol, worst


def realize_velocity(noise, box, transfer_v, window, faH, offset=(0.0, 0.0, 0.0)):
    exp = expected_velocity_modes(noise, box, transfer_v, window, faH)
    return np.stack([np.fft.irfftn(e, s=noise.shape, axes=(0, 1, 2)) + o for e, o in zip(exp, offset)])
