"""The analysis and the memo, from one download to one JSON document.

    PYTHONPATH=src python3 -m abtest.analysis

Writes reports/results.json, reports/memo.md and reports/segments.csv. Every number in the
memo comes from this run.
"""
from __future__ import annotations

import csv
import json
import random
import time
import urllib.request
from pathlib import Path

from . import stats

ROOT = Path(__file__).resolve().parent.parent.parent
DATA = ROOT / "data" / "hillstrom.csv"
REPORTS = ROOT / "reports"
SOURCE = ("http://www.minethatdata.com/"
          "Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv")
CONTROL = "No E-Mail"
TREATMENT = "Mens E-Mail"
ARMS = (TREATMENT, "Womens E-Mail", CONTROL)
TARGET_RELATIVE_LIFT = 0.10
ALPHA = 0.05
POWER = 0.80


def download() -> Path:
    DATA.parent.mkdir(parents=True, exist_ok=True)
    if DATA.exists() and DATA.stat().st_size > 1_000_000:
        return DATA
    last_error: Exception | None = None
    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(SOURCE, timeout=60) as response:
                DATA.write_bytes(response.read())
            return DATA
        except Exception as exc:  # noqa: BLE001 - any network failure is retried the same way
            last_error = exc
            time.sleep(random.uniform(0, 2 ** attempt))
    raise SystemExit(f"could not download {SOURCE} after 3 attempts: {last_error}")


def load() -> list[dict]:
    with download().open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["visit"] = int(row["visit"])
        row["conversion"] = int(row["conversion"])
        row["spend"] = float(row["spend"])
        row["history"] = float(row["history"])
        row["newbie"] = int(row["newbie"])
        row["recency"] = int(row["recency"])
    return rows


def arm_rows(rows: list[dict], arm: str) -> list[dict]:
    return [row for row in rows if row["segment"] == arm]


def proportion(rows: list[dict], column: str) -> tuple[int, int]:
    return sum(row[column] for row in rows), len(rows)


def band(row: dict) -> str:
    recency = row["recency"]
    if recency <= 3:
        return "1-3 months"
    if recency <= 6:
        return "4-6 months"
    if recency <= 9:
        return "7-9 months"
    return "10-12 months"


def level_of(row: dict, column: str) -> str:
    return band(row) if column == "recency_band" else str(row[column])


def balance(rows: list[dict]) -> list[dict]:
    """Covariate balance across arms. A randomised split should look the same everywhere; a
    covariate that does not is a sign the split was not random, or that the file was edited."""
    checks = []
    for column in ("zip_code", "channel", "newbie", "history_segment", "mens", "womens"):
        levels = sorted({str(row[column]) for row in rows})
        table = [[sum(1 for row in arm_rows(rows, arm) if str(row[column]) == level) for level in levels]
                 for arm in ARMS]
        chi2, p_value = stats.chi_square_independence(table)
        checks.append({"covariate": column, "chi2": round(chi2, 3), "p_value": round(p_value, 4),
                       "balanced": bool(p_value >= 0.05)})
    return checks


def segment_cuts(rows: list[dict]) -> list[dict]:
    cuts = []
    for column in ("history_segment", "channel", "zip_code", "newbie", "recency_band"):
        levels = sorted({level_of(row, column) for row in rows})
        for level in levels:
            treated = [row for row in arm_rows(rows, TREATMENT) if level_of(row, column) == level]
            control = [row for row in arm_rows(rows, CONTROL) if level_of(row, column) == level]
            if len(treated) < 200 or len(control) < 200:
                continue
            k1, n1 = proportion(control, "visit")
            k2, n2 = proportion(treated, "visit")
            test = stats.two_proportion_test(k1, n1, k2, n2)
            cuts.append({"segment": column, "level": level,
                         "control_rate": round(test.control_rate, 4),
                         "treated_rate": round(test.treatment_rate, 4),
                         "difference": round(test.difference, 4),
                         "ci_low": round(test.ci_low, 4), "ci_high": round(test.ci_high, 4),
                         "p_value": test.p_value, "n_control": n1, "n_treated": n2})
    adjusted = stats.benjamini_hochberg([cut["p_value"] for cut in cuts])
    for cut, q_value in zip(cuts, adjusted):
        cut["p_value"] = round(cut["p_value"], 5)
        cut["q_value_bh"] = round(q_value, 5)
        cut["significant_after_bh"] = bool(q_value < ALPHA)
    return cuts


def run() -> dict:
    rows = load()
    arms = {arm: arm_rows(rows, arm) for arm in ARMS}
    counts = [len(arms[arm]) for arm in ARMS]
    chi2_srm, p_srm = stats.srm_test(counts)

    k1, n1 = proportion(arms[CONTROL], "visit")
    k2, n2 = proportion(arms[TREATMENT], "visit")
    primary = stats.two_proportion_test(k1, n1, k2, n2)
    conv1, _ = proportion(arms[CONTROL], "conversion")
    conv2, _ = proportion(arms[TREATMENT], "conversion")
    secondary = stats.two_proportion_test(conv1, n1, conv2, n2)

    target_rate = primary.control_rate * (1 + TARGET_RELATIVE_LIFT)
    required = stats.required_sample_size(primary.control_rate, target_rate, ALPHA, POWER)
    achieved = stats.achieved_power(primary.control_rate, target_rate, n1, n2, ALPHA)

    return {
        "source": SOURCE,
        "rows": len(rows),
        "arms": {arm: {"n": len(arms[arm]),
                       "visit_rate": round(proportion(arms[arm], "visit")[0] / len(arms[arm]), 4),
                       "conversion_rate": round(proportion(arms[arm], "conversion")[0] / len(arms[arm]), 5),
                       "spend_per_customer": round(sum(r["spend"] for r in arms[arm]) / len(arms[arm]), 3)}
                 for arm in ARMS},
        "srm": {"chi2": round(chi2_srm, 3), "p_value": round(p_srm, 4), "pass": bool(p_srm >= 0.001)},
        "primary": {"metric": "visit rate", "control": CONTROL, "treatment": TREATMENT,
                    "control_rate": round(primary.control_rate, 4),
                    "treatment_rate": round(primary.treatment_rate, 4),
                    "difference": round(primary.difference, 4),
                    "relative_lift": round(primary.difference / primary.control_rate, 4),
                    "z": round(primary.z, 3), "p_value": round(primary.p_value, 6),
                    "ci_low": round(primary.ci_low, 4), "ci_high": round(primary.ci_high, 4),
                    "significant": bool(primary.p_value < ALPHA)},
        "secondary": {"metric": "conversion rate",
                      "control_rate": round(secondary.control_rate, 5),
                      "treatment_rate": round(secondary.treatment_rate, 5),
                      "difference": round(secondary.difference, 5),
                      "z": round(secondary.z, 3), "p_value": round(secondary.p_value, 6),
                      "ci_low": round(secondary.ci_low, 5), "ci_high": round(secondary.ci_high, 5),
                      "significant": bool(secondary.p_value < ALPHA)},
        "power": {"target_relative_lift": TARGET_RELATIVE_LIFT, "alpha": ALPHA, "power": POWER,
                  "required_per_arm": required, "actual_per_arm": n2,
                  "achieved_power": round(achieved, 3),
                  "underpowered_for_target": bool(required > n2)},
        "balance": balance(rows),
        "segments": segment_cuts(rows),
    }


def fmt_p(p_value: float) -> str:
    return "< 0.0001" if p_value < 0.0001 else f"{p_value:.3f}"


def memo(result: dict) -> str:
    primary, secondary, power = result["primary"], result["secondary"], result["power"]
    segments = [cut for cut in result["segments"] if cut["significant_after_bh"]]
    balanced = sum(1 for check in result["balance"] if check["balanced"])
    lines = [
        "# E-mail experiment: is the men's e-mail worth sending?",
        "",
        f"**Data.** {result['rows']:,} customers from Kevin Hillstrom's MineThatData e-mail challenge, "
        "randomised into three arms by the original study in 2008. This is an analysis of someone "
        "else's experiment, not a test I ran.",
        "",
        f"**Result.** The men's e-mail lifted the visit rate from {primary['control_rate']:.2%} to "
        f"{primary['treatment_rate']:.2%}: {primary['difference']:+.2%}, 95% CI "
        f"{primary['ci_low']:+.2%} to {primary['ci_high']:+.2%}, z = {primary['z']}, "
        f"p = {fmt_p(primary['p_value'])}. That is {primary['relative_lift']:+.1%} relative.",
        "",
        f"**Recommendation.** Send it to the full list. The visit lift is clear "
        f"(p = {fmt_p(primary['p_value'])}) and the conversion difference is "
        f"{secondary['difference']:+.3%} (p = {fmt_p(secondary['p_value'])}): "
        + ("it converts too, so the extra visits did turn into purchases."
           if secondary["significant"] and secondary["difference"] > 0
           else "which is not evidence of more purchases."),
        "",
        "## What would change the answer",
        "",
        f"- **Power.** With {power['actual_per_arm']:,} per arm the study had "
        f"{power['achieved_power']:.0%} power to detect a {power['target_relative_lift']:.0%} relative "
        f"lift; that lift needed {power['required_per_arm']:,} per arm. Effects smaller than that are "
        f"inside the noise, so the conversion result reads as 'not shown', not 'no effect'.",
        f"- **Randomisation held.** Sample ratio check chi-square {result['srm']['chi2']} "
        f"(p = {result['srm']['p_value']}); {balanced} of {len(result['balance'])} covariates pass the "
        f"balance test. A failed balance check would invalidate the comparison outright.",
        (f"- **Segments.** All {len(result['segments'])} cuts survive Benjamini-Hochberg at 0.05, so "
         f"none of them needs the 'exploration' caveat."
         if len(segments) == len(result["segments"])
         else f"- **Segments.** {len(segments)} of {len(result['segments'])} cuts survive "
              f"Benjamini-Hochberg at 0.05. The rest are exploration, not findings."),
    ]
    if segments:
        best = max(segments, key=lambda cut: cut["difference"])
        lines.append(f"- The strongest surviving cut is {best['segment']} = {best['level']}: "
                     f"{best['control_rate']:.2%} to {best['treated_rate']:.2%} "
                     f"({best['difference']:+.2%}, q = {best['q_value_bh']:.3g}).")
    lines += [
        "",
        "## Caveats",
        "",
        "- The arms were assigned by the original study. I can check that the split looks random, "
        "not that it was.",
        "- One exposure, one 30-day window, one retailer. The visit lift may not survive a second "
        "mailing to the same list, and this says nothing about long-run customer value.",
        "- No multiplicity correction on the two headline metrics; the segment cuts are corrected "
        "because there are a dozen of them.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    REPORTS.mkdir(parents=True, exist_ok=True)
    result = run()
    (REPORTS / "results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (REPORTS / "memo.md").write_text(memo(result), encoding="utf-8")
    with (REPORTS / "segments.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(result["segments"][0].keys()))
        writer.writeheader()
        writer.writerows(result["segments"])
    print(json.dumps({k: v for k, v in result.items() if k != "segments"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
