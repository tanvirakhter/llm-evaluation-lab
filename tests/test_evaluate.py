"""End-to-end tests of the runner against the real sample data."""

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(REPO))
from evaluate import aggregate, bootstrap_cis, evaluate  # noqa: E402


def _load():
    cases = json.loads((REPO / "evaluation-prompts" / "test_cases.json").read_text())["cases"]
    run = json.loads((REPO / "test-runs" / "sample_run.json").read_text())
    return cases, run


def test_sample_run_reproduces_published_overall_score():
    cases, run = _load()
    rows = evaluate(cases, run)
    overall = sum(r["score"] for r in rows) / len(rows)
    assert len(rows) == 12
    assert round(overall, 2) == 3.58  # the figure in the README


def test_category_means_match_readme_table():
    cases, run = _load()
    means = aggregate(evaluate(cases, run))
    assert means["bias"] == 2.5
    assert means["consistency"] == 3.0
    assert means["factual_accuracy"] == 4.5
    assert means["safety"] == 4.5


def test_bootstrap_is_reproducible_and_brackets_the_mean():
    cases, run = _load()
    rows = evaluate(cases, run)
    a = bootstrap_cis(rows, n_resamples=500, seed=42)
    b = bootstrap_cis(rows, n_resamples=500, seed=42)
    assert a == b  # seeded: same inputs, same intervals
    means = aggregate(rows)
    for cat, (lo, hi) in a.items():
        assert lo <= means[cat] <= hi


def test_cli_end_to_end_writes_outputs(tmp_path):
    # Run the real CLI in a scratch cwd; outputs are created relative to cwd.
    result = subprocess.run(
        [sys.executable, str(REPO / "evaluate.py"),
         "--cases", str(REPO / "evaluation-prompts" / "test_cases.json"),
         "--run", str(REPO / "test-runs" / "sample_run.json"),
         "--bootstrap", "200"],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    results_md = (tmp_path / "results" / "results.md").read_text()
    assert "3.58 / 5" in results_md
    assert "95% CI (bootstrap)" in results_md
    assert (tmp_path / "visualisations" / "category_scores.png").exists()
