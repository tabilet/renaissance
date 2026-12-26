"""Two-way record comparison (plan section 2: records "matched on their keys in both
directions" and "their values compared within tolerances frozen from T2").

Used by the driver at every dump and by the rebuild comparison. It is neither reducer nor
reference code, so sharing it does not couple the two paths.
"""
from dataclasses import dataclass, field
import math

import numpy as np


UNAVAILABLE = "unavailable"


@dataclass
class Comparison:
    only_left: list = field(default_factory=list)
    only_right: list = field(default_factory=list)
    differ: list = field(default_factory=list)     # (key, field, left, right)

    @property
    def agree(self):
        return not (self.only_left or self.only_right or self.differ)


def _is_int(x):
    return isinstance(x, (int, np.integer)) and not isinstance(x, (bool, np.bool_))


def _is_float(x):
    return isinstance(x, (float, np.floating))


def _close(a, b, rtol, atol):
    """Floats within tolerance; integers, booleans, strings and None exactly (Dots, 0054989
    item 2: IDs, memberships, counts and flags are never compared with a float tolerance, so
    1,000,000 and 1,000,001 differ). An int on one side and a float on the other differ."""
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_close(x, y, rtol, atol) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_close(a[k], b[k], rtol, atol) for k in a)
    if isinstance(a, (bool, np.bool_)) or isinstance(b, (bool, np.bool_)):
        return isinstance(a, (bool, np.bool_)) and isinstance(b, (bool, np.bool_)) and bool(a) == bool(b)
    if _is_int(a) or _is_int(b):
        return _is_int(a) and _is_int(b) and int(a) == int(b)
    if _is_float(a) and _is_float(b):
        fa, fb = float(a), float(b)
        if math.isnan(fa) or math.isnan(fb):
            return math.isnan(fa) and math.isnan(fb)
        if math.isinf(fa) or math.isinf(fb):
            return fa == fb
        return abs(fa - fb) <= atol + rtol * max(abs(fa), abs(fb))
    return type(a) is type(b) and a == b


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
            if f == UNAVAILABLE:
                # the fields each side declares unavailable must match; reasons are text
                if set(a[f]) != set(b[f]):
                    out.differ.append((k, f, sorted(a[f]), sorted(b[f])))
                continue
            r, t = tol.get(f, (rtol, atol))
            if not _close(a[f], b[f], r, t):
                out.differ.append((k, f, a[f], b[f]))
    return out
