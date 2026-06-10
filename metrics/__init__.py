"""Reference-free automated metrics. Offline, stdlib only.

- consistency.pair_agreement: agreement score for paired (paraphrase) outputs.
- deterministic.run_checks: reusable must-contain / numeric checks.
"""

from metrics.consistency import pair_agreement
from metrics.deterministic import run_checks

__all__ = ["pair_agreement", "run_checks"]
