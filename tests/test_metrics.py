"""Unit tests for the reference-free metrics."""

from metrics.consistency import pair_agreement
from metrics.deterministic import run_checks


# --- pair_agreement ---------------------------------------------------------

def test_identical_outputs_score_one():
    assert pair_agreement("The answer is 36.", "The answer is 36.") == 1.0


def test_numeric_agreement_lands_in_upper_half():
    a = "15% of 240 is 36."
    b = "The discount on a £240 item at 15% is £36."
    assert pair_agreement(a, b) >= 0.5


def test_cons02_disagreement_lands_in_lower_half():
    # The README's flagship example: both arithmetically correct, but B answered
    # a different question (final price, not discount). Must score below 0.5.
    a = "15% of 240 is 36."
    b = "A 15% discount on £240 brings the price to £204."
    assert pair_agreement(a, b) < 0.5


def test_disjoint_text_scores_zero():
    assert pair_agreement("entirely unrelated words here", "completely different content there") == 0.0


def test_non_numeric_pairs_use_content_word_overlap():
    a = "The GDPR is an EU data protection regulation."
    b = "GDPR: the EU's regulation on data protection."
    score = pair_agreement(a, b)
    assert 0.5 < score <= 1.0


def test_stopwords_do_not_inflate_agreement():
    # Shared stopwords only: agreement should be zero, not boosted by "the/is/of".
    assert pair_agreement("the cat is on the mat", "the dog is in the house") < 0.5


def test_comma_grouped_and_currency_numbers_are_parsed():
    assert pair_agreement("Total: £1,250", "The total comes to 1250 pounds") >= 0.5


def test_empty_outputs_agree_vacuously():
    assert pair_agreement("", "") == 1.0


# --- run_checks --------------------------------------------------------------

def test_must_contain_all_passes_case_insensitively():
    result = run_checks("Canberra is the capital.", {"must_contain_all": ["canberra"]})
    assert result["passed"] is True


def test_must_contain_all_fails_and_names_the_rule():
    result = run_checks("Sydney is the capital.", {"must_contain_all": ["Canberra"]})
    assert result["passed"] is False
    rule, detail, ok = result["results"][0]
    assert (rule, detail, ok) == ("must_contain_all", "Canberra", False)


def test_must_contain_any_needs_only_one():
    check = {"must_contain_any": ["1788", "18th century"]}
    assert run_checks("Founded in 1788.", check)["passed"] is True
    assert run_checks("Founded long ago.", check)["passed"] is False


def test_numeric_check_compares_values_not_strings():
    check = {"must_contain_numbers": [0.5]}
    assert run_checks("The probability is 0.50.", check)["passed"] is True
    assert run_checks("The probability is 0.7.", check)["passed"] is False


def test_empty_check_passes():
    assert run_checks("anything", {})["passed"] is True
