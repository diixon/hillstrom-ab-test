"""The statistics, written out rather than imported.

Every function is a named formula with a docstring saying which one, because the point of the
repo is that a reader can check the arithmetic. scipy supplies distributions, never the tests.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from scipy import stats as scipy_stats

Z_95 = 1.959963984540054


@dataclass(frozen=True)
class ProportionTest:
    control_rate: float
    treatment_rate: float
    difference: float
    z: float
    p_value: float
    ci_low: float
    ci_high: float


def wilson_interval(successes: int, trials: int, z: float = Z_95) -> tuple[float, float]:
    """Wilson score interval. Better than the normal approximation near 0 and 1, which matters
    here because visit rates are around 10-20%."""
    if trials == 0:
        return (0.0, 0.0)
    p = successes / trials
    denominator = 1 + z * z / trials
    centre = (p + z * z / (2 * trials)) / denominator
    margin = z * math.sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials)) / denominator
    return (max(0.0, centre - margin), min(1.0, centre + margin))


def newcombe_difference_interval(k1: int, n1: int, k2: int, n2: int, z: float = Z_95) -> tuple[float, float]:
    """Newcombe's hybrid score interval for the difference of two proportions (method 10)."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson_interval(k1, n1, z)
    l2, u2 = wilson_interval(k2, n2, z)
    difference = p2 - p1
    lower = difference - math.sqrt((p2 - l2) ** 2 + (u1 - p1) ** 2)
    upper = difference + math.sqrt((u2 - p2) ** 2 + (p1 - l1) ** 2)
    return (lower, upper)


def two_proportion_test(k1: int, n1: int, k2: int, n2: int) -> ProportionTest:
    """Pooled two-proportion z-test, two sided: the null hypothesis is one shared rate."""
    p1, p2 = k1 / n1, k2 / n2
    pooled = (k1 + k2) / (n1 + n2)
    standard_error = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    z = (p2 - p1) / standard_error if standard_error else 0.0
    p_value = 2 * (1 - scipy_stats.norm.cdf(abs(z)))
    low, high = newcombe_difference_interval(k1, n1, k2, n2)
    return ProportionTest(p1, p2, p2 - p1, z, p_value, low, high)


def required_sample_size(p1: float, p2: float, alpha: float = 0.05, power: float = 0.8) -> int:
    """Per-arm size for a two-proportion test: pooled variance under the null, unpooled under
    the alternative."""
    z_alpha = scipy_stats.norm.ppf(1 - alpha / 2)
    z_beta = scipy_stats.norm.ppf(power)
    p_bar = (p1 + p2) / 2
    numerator = (z_alpha * math.sqrt(2 * p_bar * (1 - p_bar))
                 + z_beta * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return math.ceil(numerator / (p2 - p1) ** 2)


def achieved_power(p1: float, p2: float, n1: int, n2: int, alpha: float = 0.05) -> float:
    """Power these group sizes actually have for the effect we say we care about."""
    p_bar = (p1 + p2) / 2
    standard_error = math.sqrt(p_bar * (1 - p_bar) * (1 / n1 + 1 / n2))
    if standard_error == 0:
        return 0.0
    z_alpha = scipy_stats.norm.ppf(1 - alpha / 2)
    shift = abs(p2 - p1) / standard_error
    return float(scipy_stats.norm.cdf(shift - z_alpha) + scipy_stats.norm.cdf(-shift - z_alpha))


def srm_test(observed: list[int], expected_share: list[float] | None = None) -> tuple[float, float]:
    """Sample ratio mismatch: chi-square goodness of fit against the intended allocation."""
    total = sum(observed)
    shares = expected_share or [1 / len(observed)] * len(observed)
    expected = [total * share for share in shares]
    chi2 = sum((o - e) ** 2 / e for o, e in zip(observed, expected))
    p_value = 1 - scipy_stats.chi2.cdf(chi2, len(observed) - 1)
    return chi2, p_value


def chi_square_independence(table: list[list[int]]) -> tuple[float, float]:
    """Chi-square test of independence, used for covariate balance across arms."""
    chi2, p_value, _, _ = scipy_stats.chi2_contingency(table)
    return float(chi2), float(p_value)


def benjamini_hochberg(p_values: list[float]) -> list[float]:
    """BH step-up adjusted p-values: with a dozen segment cuts, an unadjusted 0.05 finds a
    false positive roughly half the time."""
    n = len(p_values)
    order = sorted(range(n), key=lambda i: p_values[i])
    adjusted = [0.0] * n
    running = 1.0
    for rank, index in enumerate(reversed(order), start=1):
        position = n - rank + 1
        running = min(running, p_values[index] * n / position)
        adjusted[index] = min(1.0, running)
    return adjusted
