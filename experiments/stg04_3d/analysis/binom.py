"""Exact binomial tails for the false-claim cutoffs (plan section 5.1, False claims).

Uses integer arithmetic: with p = 1/20, P(X >= k) = sum_j C(n, j) 19^(n-j) / 20^n.
"""
from fractions import Fraction
from functools import lru_cache
from math import comb


@lru_cache(maxsize=None)
def _tail_numerators(n):
    """Integer numerators N_k with P(X >= k) = N_k / 20^n, for k = 0 .. n + 1."""
    terms = [comb(n, j) * 19 ** (n - j) for j in range(n + 1)]
    out = [0] * (n + 2)
    for k in range(n, -1, -1):
        out[k] = out[k + 1] + terms[k]
    return tuple(out)


def upper_tail(n, k):
    """P(X >= k) for X ~ Binomial(n, 1/20), exactly."""
    k = min(max(k, 0), n + 1)
    return Fraction(_tail_numerators(n)[k], 20 ** n)


@lru_cache(maxsize=None)
def smallest_k(n):
    """Smallest integer k with P(X >= k) <= 1/100."""
    tails, denom = _tail_numerators(n), 20 ** n
    for k in range(n + 2):
        if 100 * tails[k] <= denom:
            return k
    raise AssertionError("unreachable")


def cutoff(n):
    """c(n) = k - 2: the most false claims allowed in n tested mocks (a project cutoff)."""
    return smallest_k(n) - 2
