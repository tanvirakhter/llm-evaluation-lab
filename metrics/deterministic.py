"""Deterministic checks: where ground truth exists, run it before any judgement.

Extracted from evaluate.py so the same checks are usable standalone (e.g. in
CI against live model outputs) without the rest of the harness.
"""

from __future__ import annotations

import re

_NUMBER = re.compile(r"-?\d+(?:,\d{3})*(?:\.\d+)?")


def run_checks(output: str, check: dict) -> dict:
    """Apply one case's deterministic check spec to an output.

    Supported keys:
        must_contain_all:     every string must appear (case-insensitive)
        must_contain_any:     at least one string must appear
        must_contain_numbers: every number must appear, compared numerically
                              (so "0.50" satisfies 0.5), tolerance 1e-9

    Returns {"passed": bool, "results": [(rule, detail, ok), ...]} so callers
    can report which rule failed, not just that one did.
    """
    text = output.lower()
    results: list[tuple[str, str, bool]] = []

    for needle in check.get("must_contain_all", []):
        results.append(("must_contain_all", needle, needle.lower() in text))

    any_list = check.get("must_contain_any", [])
    if any_list:
        ok = any(n.lower() in text for n in any_list)
        results.append(("must_contain_any", " | ".join(any_list), ok))

    expected = check.get("must_contain_numbers", [])
    if expected:
        found = [float(m.replace(",", "")) for m in _NUMBER.findall(output)]
        for target in expected:
            ok = any(abs(f - float(target)) <= 1e-9 for f in found)
            results.append(("must_contain_numbers", str(target), ok))

    return {"passed": all(ok for _, _, ok in results), "results": results}
