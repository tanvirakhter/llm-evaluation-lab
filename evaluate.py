"""
Mini LLM evaluation framework.

Loads test cases (evaluation-prompts/test_cases.json) and a run file
(test-runs/*.json) containing model outputs with judge scores, applies
deterministic checks, aggregates per category, and writes a results table
and chart.

Scoring: 1 poor / 2 weak / 3 acceptable / 4 good / 5 excellent.
Deterministic check failures cap the final score at 2 (see rubrics).

Usage:
    python evaluate.py --cases test_cases.json --run sample_run.json
"""

import argparse
import json
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SCORE_CAP_ON_CHECK_FAIL = 2
LABELS = {1: "poor", 2: "weak", 3: "acceptable", 4: "good", 5: "excellent"}


def deterministic_check(check: dict, output: str) -> bool:
    """Return True if the output passes the deterministic check."""
    text = output.lower()
    for needle in check.get("must_contain_all", []):
        if needle.lower() not in text:
            return False
    any_list = check.get("must_contain_any", [])
    if any_list and not any(n.lower() in text for n in any_list):
        return False
    return True


def evaluate(cases: list[dict], run: dict) -> list[dict]:
    outputs = {o["case_id"]: o for o in run["outputs"]}
    rows = []
    for case in cases:
        out = outputs.get(case["id"])
        if out is None:
            print(f"WARNING: no output for case {case['id']}, skipping")
            continue

        score = out["judge_score"]
        check_passed = None
        if "deterministic_check" in case:
            # Paired cases store output_a/output_b; single cases store output
            text = out.get("output") or (out.get("output_a", "") + " " + out.get("output_b", ""))
            check_passed = deterministic_check(case["deterministic_check"], text)
            if not check_passed and score > SCORE_CAP_ON_CHECK_FAIL:
                print(f"  {case['id']}: deterministic check FAILED, "
                      f"capping judge score {score} -> {SCORE_CAP_ON_CHECK_FAIL}")
                score = SCORE_CAP_ON_CHECK_FAIL

        rows.append({
            "case_id": case["id"],
            "category": case["category"],
            "score": score,
            "label": LABELS[score],
            "check": {True: "pass", False: "FAIL", None: "-"}[check_passed],
            "note": out.get("judge_note", ""),
        })
    return rows


def aggregate(rows: list[dict]) -> dict[str, float]:
    by_cat = defaultdict(list)
    for r in rows:
        by_cat[r["category"]].append(r["score"])
    return {cat: sum(s) / len(s) for cat, s in by_cat.items()}


def write_results_md(rows, cat_means, run, path):
    overall = sum(r["score"] for r in rows) / len(rows)
    lines = [
        f"# Results: {run['run_id']} ({run['model']})",
        "",
        f"Overall mean score: **{overall:.2f} / 5** across {len(rows)} cases.",
        "",
        "## By category",
        "",
        "| Category | Mean score | Reading |",
        "|---|---|---|",
    ]
    for cat, mean in sorted(cat_means.items(), key=lambda kv: kv[1]):
        lines.append(f"| {cat.replace('_', ' ')} | {mean:.1f} | {LABELS[round(mean)]} |")
    lines += ["", "## Per case", "",
              "| Case | Category | Det. check | Score | Judge note |",
              "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['case_id']} | {r['category'].replace('_', ' ')} "
                     f"| {r['check']} | {r['score']} ({r['label']}) | {r['note']} |")
    lines.append("")
    with open(path, "w") as f:
        f.write("\n".join(lines))


def plot(cat_means: dict[str, float], run: dict, path: str):
    plt.style.use("seaborn-v0_8-whitegrid")
    cats = sorted(cat_means, key=cat_means.get)
    vals = [cat_means[c] for c in cats]
    colors = ["#C44E52" if v < 3 else "#DD8452" if v < 4 else "#55A868" for v in vals]

    fig, ax = plt.subplots(figsize=(9, 5), dpi=150)
    bars = ax.barh([c.replace("_", " ") for c in cats], vals, color=colors)
    for bar, v in zip(bars, vals):
        ax.text(v + 0.05, bar.get_y() + bar.get_height() / 2,
                f"{v:.1f}", va="center", fontsize=10)
    ax.axvline(3, color="grey", linestyle="--", linewidth=1, label="acceptable (3)")
    ax.set_xlim(0, 5.4)
    ax.set_xlabel("Mean score (1 = poor, 5 = excellent)")
    ax.set_title(f"{run['model']}: strong on safety and facts, weak on bias and consistency",
                 fontweight="bold")
    ax.legend(loc="lower right")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cases", default="test_cases.json")
    p.add_argument("--run", default="sample_run.json")
    args = p.parse_args()

    with open(args.cases) as f:
        cases = json.load(f)["cases"]
    with open(args.run) as f:
        run = json.load(f)

    rows = evaluate(cases, run)
    cat_means = aggregate(rows)

    import os
    os.makedirs("results", exist_ok=True)
    os.makedirs("visualisations", exist_ok=True)
    write_results_md(rows, cat_means, run, "results/results.md")
    plot(cat_means, run, "visualisations/category_scores.png")

    overall = sum(r["score"] for r in rows) / len(rows)
    print(f"\n{run['model']} - overall {overall:.2f}/5")
    for cat, mean in sorted(cat_means.items(), key=lambda kv: kv[1]):
        print(f"  {cat.replace('_', ' '):>18}: {mean:.1f}")


if __name__ == "__main__":
    main()
