"""Known-value tests for the formulas. Each test pins a number a reader can recompute."""
import math

import pytest

from abtest import stats


def test_two_proportion_ztest_matches_a_hand_computation():
    # 100/1000 vs 130/1000. pooled p = 0.115, se = sqrt(0.115*0.885*(2/1000)) = 0.014266
    result = stats.two_proportion_test(100, 1000, 130, 1000)
    assert result.control_rate == pytest.approx(0.10)
    assert result.treatment_rate == pytest.approx(0.13)
    assert result.z == pytest.approx(0.03 / 0.014266, rel=1e-4)
    assert result.p_value == pytest.approx(0.0355, abs=5e-4)


def test_wilson_interval_stays_inside_zero_and_one_at_the_extremes():
    low, high = stats.wilson_interval(0, 50)
    assert 0.0 <= low < high < 0.2
    low, high = stats.wilson_interval(50, 50)
    assert 0.8 < low < high <= 1.0


def test_wilson_coverage_is_close_to_nominal():
    import random
    random.seed(7)
    p, n, trials = 0.10, 200, 400
    covered = 0
    for _ in range(trials):
        k = sum(1 for _ in range(n) if random.random() < p)
        low, high = stats.wilson_interval(k, n)
        covered += low <= p <= high
    assert 0.93 <= covered / trials <= 0.98


def test_difference_interval_contains_the_point_estimate():
    result = stats.two_proportion_test(573, 21306, 1269, 21307)
    assert result.ci_low < result.difference < result.ci_high
    assert result.ci_low > 0


def test_required_sample_size_reproduces_the_power_it_promises():
    p1, p2 = 0.10, 0.11
    n = stats.required_sample_size(p1, p2, alpha=0.05, power=0.8)
    assert stats.achieved_power(p1, p2, n, n, 0.05) >= 0.79


def test_power_increases_with_sample_size():
    assert stats.achieved_power(0.10, 0.11, 5000, 5000) < stats.achieved_power(0.10, 0.11, 20000, 20000)


def test_srm_flags_an_unbalanced_split_and_passes_a_balanced_one():
    _, p_balanced = stats.srm_test([21307, 21387, 21306])
    assert p_balanced > 0.5
    _, p_broken = stats.srm_test([25000, 20000, 19000])
    assert p_broken < 0.001


def test_benjamini_hochberg_leaves_a_single_p_value_unchanged():
    assert stats.benjamini_hochberg([0.03]) == [pytest.approx(0.03)]


def test_benjamini_hochberg_is_monotone_and_bounded():
    adjusted = stats.benjamini_hochberg([0.001, 0.01, 0.04, 0.2])
    assert all(0 <= q <= 1 for q in adjusted)
    assert adjusted == sorted(adjusted)
    assert all(q >= p for q, p in zip(adjusted, [0.001, 0.01, 0.04, 0.2]))
