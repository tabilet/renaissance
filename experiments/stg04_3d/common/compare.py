"""Two-way record comparison (plan section 2: records "matched on their keys in both
directions" and "their values compared within tolerances frozen from T2").

Used by the driver at every dump and by the rebuild comparison. It is neither reducer nor
reference code, so sharing it does not couple the two paths.
"""
from dataclasses import dataclass, field
import math


@dataclass
class Comparison:
    only_left: list = field(default_factory=list)
    only_right: list = field(default_factory=list)
    differ: list = field(default_factory=list)     # (key, field, left, right)

    @property
    def agree(self):
        return not (self.only_left or self.only_right or self.differ)


def _close(a, b, rtol, atol):
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_close(x, y, rtol, atol) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_close(a[k], b[k], rtol, atol) for k in a)
    if isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str) or isinstance(b, str) \
            or a is None or b is None:
        return a == b
    try:
        fa, fb = float(a), float(b)
    except (TypeError, ValueError):
        return a == b
    if math.isnan(fa) or math.isnan(fb):
        return math.isnan(fa) and math.isnan(fb)
    return abs(fa - fb) <= atol + rtol * max(abs(fa), abs(fb))


def compare(left, right, rtol=1e-9, atol=0.0, tolerances=None):
    """left, right: {key: {field: value}}. tolerances: {field: (rtol, atol)} overrides.
    A key or field present on one side only is a failure."""
    tol = tolerances or {}
    out = Comparison()
    for k in left:
        if k not in right:
            out.only_left.append(k)
    for k in right:
        if k not in left:
            out.only_right.append(k)
    for k in left:
        if k not in right:
            continue
        a, b = left[k], right[k]
        for f in set(a) | set(b):
            if f not in a or f not in b:
                (out.only_left if f in a else out.only_right).append((k, f))
                continue
            r, t = tol.get(f, (rtol, atol))
            if not _close(a[f], b[f], r, t):
                out.differ.append((k, f, a[f], b[f]))
    return out
