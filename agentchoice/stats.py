"""Small, dependency-free statistics used across the audit."""
from __future__ import annotations

import math
import random
from typing import Sequence


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a proportion, as fractions."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, mid - half), min(1.0, mid + half))


def _gammainc_upper_reg(a: float, x: float) -> float:
    """Regularized upper incomplete gamma Q(a, x) (Numerical Recipes)."""
    if x <= 0:
        return 1.0
    gln = math.lgamma(a)
    if x < a + 1:  # series for P, return 1 - P
        ap, s, d = a, 1.0 / a, 1.0 / a
        for _ in range(500):
            ap += 1
            d *= x / ap
            s += d
            if abs(d) < abs(s) * 1e-15:
                break
        return max(0.0, 1.0 - s * math.exp(-x + a * math.log(x) - gln))
    b = x + 1 - a  # continued fraction for Q
    c, d = 1.0 / 1e-300, 1.0 / b
    h = d
    for i in range(1, 500):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def chi2_sf(x: float, df: int) -> float:
    """Survival function of the chi-square distribution."""
    return _gammainc_upper_reg(df / 2.0, x / 2.0)


def chi2_uniform(counts: Sequence[int]) -> dict:
    """Goodness-of-fit test of counts against a uniform distribution."""
    n, k = sum(counts), len(counts)
    if n == 0 or k < 2:
        return {"chi2": None, "df": k - 1, "p": None, "n": n}
    exp = n / k
    stat = sum((c - exp) ** 2 / exp for c in counts)
    return {"chi2": round(stat, 2), "df": k - 1, "p": chi2_sf(stat, k - 1), "n": n}


def norm_sf(z: float) -> float:
    return 0.5 * math.erfc(z / math.sqrt(2))


def two_proportion(k1: int, n1: int, k2: int, n2: int) -> dict:
    """Two-sided z test that two proportions differ (pooled)."""
    if not n1 or not n2:
        return {"diff": None, "z": None, "p": None}
    p1, p2 = k1 / n1, k2 / n2
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    if se == 0:
        return {"diff": p1 - p2, "z": 0.0, "p": 1.0}
    z = (p1 - p2) / se
    return {"diff": p1 - p2, "z": z, "p": 2 * norm_sf(abs(z))}


def paired_bootstrap_tier(scores: dict[str, dict[str, float]], higher_better: bool = True,
                          iters: int = 4000, alpha: float = 0.05, seed: int = 7) -> dict:
    """Which vendors are statistically tied with the best one.

    scores: vendor -> {unit_id -> score}. Units (e.g. seed companies) are resampled
    with replacement; a vendor joins the tier unless the (1 - alpha) bootstrap
    interval of (best - vendor) on shared units lies strictly on the best's side.
    """
    sign = 1 if higher_better else -1
    means = {v: sum(s.values()) / len(s) for v, s in scores.items() if s}
    if not means:
        return {"best": None, "tier": [], "means": {}}
    best = max(means, key=lambda v: sign * means[v])
    rng = random.Random(seed)
    tier, intervals = [best], {}
    for v in means:
        if v == best:
            continue
        units = sorted(set(scores[best]) & set(scores[v]))
        if len(units) < 2:
            continue
        diffs = [sign * (scores[best][u] - scores[v][u]) for u in units]
        boot = sorted(sum(diffs[rng.randrange(len(diffs))] for _ in diffs) / len(diffs)
                      for _ in range(iters))
        lo, hi = boot[int(alpha / 2 * iters)], boot[int((1 - alpha / 2) * iters) - 1]
        intervals[v] = (lo, hi)
        if lo <= 0:
            tier.append(v)
    return {"best": best, "tier": tier, "means": means, "diff_ci": intervals}


def hhi(shares: Sequence[float]) -> float:
    """Herfindahl concentration of shares given as fractions (1 = monopoly)."""
    return sum(s * s for s in shares)
