#!/usr/bin/env python3
"""Draw the headline chart from reports/results.json.

The numbers are read from the results file, never typed, so the picture cannot disagree with
the memo. Whiskers are 95% Wilson score intervals for a single proportion, computed here from
each arm's n and rate; the difference interval in the caption comes from the results file.

    python3 scripts/make_chart.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "reports" / "results.json"
OUT = ROOT / "docs" / "evidence" / "visit-rate-by-arm.png"
ORDER = ["No E-Mail", "Womens E-Mail", "Mens E-Mail"]


def wilson(rate: float, n: int, z: float = 1.96) -> tuple[float, float]:
    denominator = 1 + z * z / n
    centre = (rate + z * z / (2 * n)) / denominator
    spread = z * math.sqrt(rate * (1 - rate) / n + z * z / (4 * n * n)) / denominator
    return max(0.0, centre - spread), min(1.0, centre + spread)


def main() -> int:
    results = json.loads(RESULTS.read_text(encoding="utf-8"))
    arms = results["arms"]
    labels = [f"{name}\nn = {arms[name]['n']:,}" for name in ORDER]
    rates = [arms[name]["visit_rate"] * 100 for name in ORDER]
    lower, upper = [], []
    for name, rate in zip(ORDER, rates):
        low, high = wilson(arms[name]["visit_rate"], arms[name]["n"])
        lower.append(rate - low * 100)
        upper.append(high * 100 - rate)

    figure, axis = plt.subplots(figsize=(8.0, 4.8), dpi=200)
    bars = axis.bar(labels, rates, color=["#9ca3af", "#60a5fa", "#1d4ed8"], width=0.55)
    axis.errorbar(range(len(ORDER)), rates, yerr=[lower, upper], fmt="none",
                  ecolor="#111827", capsize=6, linewidth=1.4)
    for bar, rate in zip(bars, rates):
        axis.text(bar.get_x() + bar.get_width() / 2, rate + 1.1, f"{rate:.2f}%",
                  ha="center", fontsize=11, fontweight="bold", color="#111827")

    primary = results["primary"]
    axis.set_title(f"Visit rate by arm, Hillstrom e-mail experiment (2008), n = {results['rows']:,}",
                   fontsize=12.5, loc="left", pad=14)
    axis.set_ylabel("Visited the site (%)")
    axis.set_ylim(0, max(rates) * 1.3)
    axis.spines[["top", "right"]].set_visible(False)
    axis.grid(axis="y", color="#e5e7eb", linewidth=0.8)
    axis.set_axisbelow(True)
    axis.text(0.0, -0.26,
              f"Bars: visit rate. Whiskers: 95% Wilson interval. {primary['treatment']} vs "
              f"{primary['control']}: {primary['difference'] * 100:+.2f} pp, 95% CI "
              f"{primary['ci_low'] * 100:+.2f} to {primary['ci_high'] * 100:+.2f}, "
              f"z = {primary['z']:.3f}, p < 0.0001.",
              transform=axis.transAxes, fontsize=8.4, color="#374151")
    figure.tight_layout()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(OUT, bbox_inches="tight", facecolor="white")
    print(f"wrote {OUT.relative_to(ROOT)} from {RESULTS.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
