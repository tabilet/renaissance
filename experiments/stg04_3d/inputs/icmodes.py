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
    return worst <= rtol, worst


def realize(noise, box, transfer, window):
    return np.fft.irfftn(expected_modes(noise, box, transfer, window), s=noise.shape, axes=(0, 1, 2))
