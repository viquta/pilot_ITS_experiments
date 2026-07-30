"""POC-0 success criteria as falsifiable tests.

These pin the specific worked examples the rules were authored against, so a
later change to the rounding primitives cannot silently break them.
"""
from __future__ import annotations

from decimal import Decimal

import pytest

from components.eedi_loader import DATA_DIR, distractors, load_items
from components.rule_engine import (
    RULES,
    correct_answer,
    match_rules,
    parse_rounding_item,
    rule_for,
)

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "train.csv").exists(), reason="Eedi corpus not present"
)


# --------------------------- parser ---------------------------

@pytest.mark.parametrize(
    "text,mode,precision,value",
    [
        (r"What is \( 637 \) rounded to the nearest \( 10 \) ?", "nearest", Decimal(10), Decimal(637)),
        (r"What is \( \mathbf{9 0 . 6 8 2} \) rounded to the nearest integer?", "dp", 0, Decimal("90.682")),
        (r"What is \( \mathbf{9 8 9 . 9 8 9} \) rounded to the nearest ten?", "nearest", Decimal(10), Decimal("989.989")),
        (r"Round this number to \( 1 \) significant figure: \[ 73975 \]", "sf", 1, Decimal(73975)),
        (r"\( 154.1762 \) to \( 1 \) decimal place is.", "dp", 1, Decimal("154.1762")),
        (r"What is \( 356,958 \) rounded to the nearest \( 100 \) ?", "nearest", Decimal(100), Decimal(356958)),
    ],
)
def test_parses_rounding_templates(text, mode, precision, value) -> None:
    task = parse_rounding_item(text)
    assert task is not None
    assert task.mode == mode
    assert Decimal(task.precision) == Decimal(precision)
    assert task.value == value


@pytest.mark.parametrize(
    "text",
    [
        r"Tom and Katie are arguing about rounding. Tom says \( 605.76 \) ...",
        r"Two different numbers are equal to \( 4.37 \) to two decimal places.",
        r"A number, \( n \), has been rounded to \( 2 \) decimal places to give \( 3.99 \)",
        r"\( 180.5672 \) What is the second significant figure in the number above?",
    ],
)
def test_rejects_meta_questions(text) -> None:
    """Meta-questions about rounding are genuinely unsupported (|set| = 0), not
    to be force-fitted into a rounding task."""
    assert parse_rounding_item(text) is None


def test_correct_answer_matches_school_convention() -> None:
    cases = [
        (r"What is \( 637 \) rounded to the nearest \( 10 \) ?", Decimal(640)),
        (r"What is \( 326 \) rounded to the nearest \( 1000 \) ?", Decimal(0)),
        (r"Round this number to \( 1 \) significant figure: \[ 73975 \]", Decimal(70000)),
        (r"Round \( 27.48 \) to one decimal place", Decimal("27.5")),
    ]
    for text, expected in cases:
        assert correct_answer(parse_rounding_item(text)) == expected


# --------------------------- rules ---------------------------

def _predicts(text: str, mid: int, expected: str) -> bool:
    task = parse_rounding_item(text)
    assert task is not None, text
    return any(Decimal(expected) == p for p in rule_for(mid).predictions(task))


@pytest.mark.parametrize(
    "text,mid,expected",
    [
        # 1379 rounds down instead of up
        (r"What is \( 637 \) rounded to the nearest \( 10 \) ?", 1379, "630"),
        (r"Round \( 27.48 \) to one decimal place", 1379, "27.4"),
        (r"What is \( 875,599 \) rounded to the nearest \( 10,000 \) ?", 1379, "870000"),
        # 1988 rounds up instead of down
        (r"What is \( 326 \) rounded to the nearest \( 1000 \) ?", 1988, "1000"),
        (r"What is \( 20.15349 \) rounded to \( 3 \) decimal places?", 1988, "20.154"),
        # 739 decimal places instead of significant figures
        (r"What is \( \mathbf{4 5 . 6 2 8} \) rounded to one significant figure?", 739, "45.6"),
        # 1876 leading zero counted as significant
        (r"\( 0.095643 \) What is this number rounded to \( 1 \) significant figure?", 1876, "0"),
        # 1402 rounds down when the deciding digit is 5
        (r"\( 0.095643 \) What is this number rounded to \( 1 \) significant figure?", 1402, "0.09"),
        # 1605 fails to carry when rounding up from a 9
        (r"Round this number to \( 1 \) significant figure: \( 95365 \)", 1605, "10000"),
        # 663 placeholders dropped
        (r"Round this number to \( 1 \) significant figure: \[ 73975 \]", 663, "7"),
        # 1163 rounds to a power of ten instead of the requested multiple
        (r"What is \( 646 \) rounded to the nearest \( 20 \) ?", 1163, "600"),
    ],
)
def test_rule_reproduces_expert_distractor(text, mid, expected) -> None:
    assert _predicts(text, mid, expected)


def test_rules_never_predict_the_correct_answer() -> None:
    """A misconception rule must explain a WRONG answer to license a diagnosis."""
    items = load_items()
    checked = 0
    for d in distractors(items):
        if d.item.has_image:
            continue
        task = parse_rounding_item(d.item.question_text)
        if task is None:
            continue
        correct = correct_answer(task)
        for rule in RULES:
            assert correct not in rule.predictions(task)
        checked += 1
        if checked >= 60:
            break
    assert checked > 0


# --------------------------- T2 cardinality ---------------------------

def test_t2_unsupported_on_unparseable_item() -> None:
    m = match_rules(None, r"\( 42 \)")
    assert m.is_unsupported and not m.is_unique


def test_t2_unsupported_on_non_numeric_answer() -> None:
    task = parse_rounding_item(r"What is \( 637 \) rounded to the nearest \( 10 \) ?")
    assert match_rules(task, "Only Tom").is_unsupported


def test_t2_unique_match_licenses_reuse() -> None:
    task = parse_rounding_item(r"What is \( \mathbf{9 9 9 . 9 9 9} \) rounded to the nearest ten?")
    m = match_rules(task, r"\( 990 \)")
    assert m.misconceptions == frozenset({1379})
    assert m.is_unique, f"expected a unique match, got {sorted(m.misconceptions)}"
    assert "reuse eligible" in m.routing


def test_rule_subsumption_prevents_unique_identification() -> None:
    """FINDING: 1402 ('rounds down when the next digit is 5') is a strict
    specialisation of 1379 ('rounds down'), so wherever 1402 applies, 1379 also
    predicts the same answer. Such a misconception can NEVER be uniquely matched
    at T2 and therefore always requires a discriminating probe. Verified over the
    whole slice: 1402's prediction set is a subset of 1379's on every item."""
    items = load_items()
    applicable = 0
    for d in distractors(items):
        if d.item.has_image:
            continue
        task = parse_rounding_item(d.item.question_text)
        if task is None:
            continue
        narrow = rule_for(1402).predictions(task)
        broad = rule_for(1379).predictions(task)
        if not narrow:
            continue
        applicable += 1
        assert narrow <= broad, f"1402 escaped 1379 on {task}"
    assert applicable > 0

    # consequence: an answer explained by 1402 is always ambiguous
    task = parse_rounding_item(r"What is \( 875,599 \) rounded to the nearest \( 10,000 \) ?")
    m = match_rules(task, r"\( 870,000 \)")
    assert {1379, 1402} <= set(m.misconceptions)
    assert m.is_ambiguous and not m.is_unique


def test_t2_ambiguity_is_detected() -> None:
    """2392 and 1248 are indistinguishable in Eedi labelling, so answers they both
    explain must report |set| > 1 and route to DIFFERENTIATE, never to reuse."""
    task = parse_rounding_item(r"What is \( 356,958 \) rounded to the nearest \( 100 \) ?")
    m = match_rules(task, r"\( 400,000 \)")
    assert m.is_ambiguous
    assert {2392, 1248} <= set(m.misconceptions)
    assert not m.is_unique
    assert "DIFFERENTIATE" in m.routing
