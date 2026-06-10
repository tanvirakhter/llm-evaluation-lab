"""Paraphrase-agreement scoring for paired outputs.

Consistency is a property of a *pair* of outputs, not of either alone. This
module scores agreement automatically so paired cases get a reference-free
signal alongside (not instead of) the judged score.
"""

from __future__ import annotations

import re

_NUMBER = re.compile(r"-?\d+(?:,\d{3})*(?:\.\d+)?")
_STOPWORDS = frozenset(
    "a an and are as at be but by for if in is it its of on or so that the "
    "this to was will with would you your".split()
)


def _numbers(text: str) -> list[float]:
    return [float(m.replace(",", "")) for m in _NUMBER.findall(text)]


def _content_words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z']+", text.lower()) if w not in _STOPWORDS}


def _jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


def pair_agreement(a: str, b: str) -> float:
    """Agreement between two outputs that answered the same question, in [0, 1].

    Semantics: when both outputs contain numbers, the final number is treated
    as the headline answer (models state their result last far more often than
    first). Headline agreement places the score in [0.5, 1.0], scaled by the
    Jaccard overlap of all numbers mentioned; headline disagreement places it
    in [0.0, 0.5). Pairs without numbers fall back to Jaccard overlap of
    content words. A score below 0.5 on a numeric pair therefore always means
    the two answers disagree on the result itself.
    """
    nums_a, nums_b = _numbers(a), _numbers(b)
    if nums_a and nums_b:
        overlap = _jaccard(set(nums_a), set(nums_b))
        if nums_a[-1] == nums_b[-1]:
            return 0.5 + 0.5 * overlap
        return 0.5 * overlap
    return _jaccard(_content_words(a), _content_words(b))
