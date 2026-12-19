"""The initial x_H2 at z = 200, read from a published figure (prep plan section 5 item 4).

Peter chose on 2026-12-19 (19:36 UTC) to take the value from a published figure for now and
to plan a recomputation alongside it. The source is Galli & Palla (2013), "The Dawn of
Chemistry", ARA&A 51, 163, arXiv:1211.3319v1, Figure 2 (page 15 of the arXiv PDF): fractional
abundances of the main molecules against redshift (1 + z), computed for WMAP7
(h = 0.704, Omega_b = 0.0455, Omega_dm = 0.228). The paper gives the history only as figures;
its text gives the freeze-out value at z = 10, which is used here to check the axis reading.

How the value was read (2026-12-19, about 19:40 UTC, from the PDF rendered in a browser at
4x magnification; the figure is not stored here):

- x axis: the minor ticks at 1 + z = 200, 300 (the phase II/III boundary line), 400 and 500
  sit at the positions log10 spacing predicts, about 73 CSS px per decade, so 1 + z = 201 is
  0.6 px from the 200 tick.
- y axis: log10(number fraction), ticks every 5 decades, about 8.65 CSS px per decade.
- H2 at 1 + z = 201: two separate readings gave log10 = -9.36 and -9.51. The curve rises by
  about 1.7 decades between 1 + z = 300 and 150 here, so a 1.5 px error in x moves the value
  by about 0.12 decades; the line is about 1 px wide (0.12 decades).
- Axis check: the same calibration gives log10 = -6.21 per baryon at the plot's right edge,
  1 + z = 10; the curve is flat there, so 1 + z = 11 (z = 10) reads the same within the line
  width. Converted to per H nucleus (x 1.081) that is 6.7e-7, against the text's freeze-out
  6.3e-7 at z = 10, 0.03 dex apart (Dots' H2 review, item 1).

The figure's unit is per baryon, and the paper's equation 18 counts baryons as nuclei
(n_b = Omega_b rho_cr / (mu m_H), mu = 4 / (4 - 3 Y_p)). The plan's x_H2 is per hydrogen
nucleus (section 1), so x_H2 = x_fig * n_b / n_H with n_b / n_H = 1 + Y / (4 (1 - Y)).
The cosmology is WMAP7, not the plan's Planck 2018 values; that difference is not corrected
here, and the stated range is the reading's only, not a physical uncertainty (Dots' H2 review,
item 1). Both are reasons for the recomputation plan
(docs/drafts/stg04-3d-xh2-recompute-plan.md)."""

LOG10_READINGS = (-9.36, -9.51)      # log10(n_H2 / n_b) at 1 + z = 201, two readings
READING_HALF_RANGE_DEX = 0.2         # combined x position and line width, rounded up
LOG10_AXIS_CHECK = (-6.21, -6.20)    # read per baryon at 1 + z = 10 to 11, and the text's 6.3e-7
Y_PLAN = 0.245

SOURCE = ("Galli & Palla 2013, ARA&A 51, 163 (arXiv:1211.3319v1), Figure 2, H2 curve read at "
          "1 + z = 201; WMAP7 cosmology; per baryon (nuclei, their eq. 18), converted to per H "
          "nucleus with Y = 0.245")


def per_h_nucleus(x_per_baryon, Y=Y_PLAN):
    """n_H2 / n_H from n_H2 / n_b, with n_b = n_H + n_He and helium mass 4 m_H."""
    if not (0.0 <= Y < 1.0):
        raise ValueError("Y must be in [0, 1)")
    return x_per_baryon * (1.0 + Y / (4.0 * (1.0 - Y)))


def record():
    """The value passed as --x-h2, its range and its source."""
    central = sum(LOG10_READINGS) / len(LOG10_READINGS)
    lo, hi = central - READING_HALF_RANGE_DEX, central + READING_HALF_RANGE_DEX
    return {"z": 200.0,
            "x_h2": float(f"{per_h_nucleus(10.0 ** central):.2g}"),
            "x_h2_low": float(f"{per_h_nucleus(10.0 ** lo):.2g}"),
            "x_h2_high": float(f"{per_h_nucleus(10.0 ** hi):.2g}"),
            "unit": "n_H2 / n_H",
            "source": SOURCE}
