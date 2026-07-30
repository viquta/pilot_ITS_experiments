"""T2 rule matching: executable misconception rules over rounding tasks (§1.3).

Each rule is an *executable procedure*: given a parsed item it predicts the answer
a learner holding that misconception would produce. This is the precondition for
representing misconceptions as rules at all — Orton (1983) found errors in this
kind of task to be systematic and rule-governed rather than random (§2.3).

Two deliberate design points, both load-bearing for the architecture:

1. **A rule may predict a SET of answers.** Some misconceptions admit variants
   (e.g. "changes multiple place values" does not fix *which* place). Predicting a
   set is honest; forcing a single prediction would either over-claim or lose rows.

2. **`match_rules` returns a SET of misconceptions**, and its cardinality drives
   control flow (§1.3):
       |set| = 1  unique   -> reuse eligible (with sufficient reuse-confidence)
       |set| > 1  ambiguous-> reuse prohibited, route to DIFFERENTIATE
       |set| = 0  unsupported -> full inference, else explicit unknown outcome
   Ambiguity is a signal identifying episodes where reasoning is genuinely
   required, not a cache failure.

Predictions equal to the correct answer are dropped: a misconception rule must
explain a *wrong* answer to license a diagnosis.

KB_VERSION participates in the T2 cache key (item_version, canonical_answer,
kb_version); bump it whenever a rule changes.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_FLOOR, Decimal
from typing import Callable

from components.canonicalise import to_decimal

from .rounding import (
    RoundingTask,
    ceil_answer,
    correct_answer,
    floor_answer,
    quantum,
    round_to,
)

KB_VERSION = "rounding-kb-v2"

Predictor = Callable[[RoundingTask], set[Decimal]]


@dataclass(frozen=True)
class Rule:
    """An executable rule for one misconception."""

    misconception_id: int
    name: str
    predict: Predictor = field(repr=False)
    note: str = ""

    def predictions(self, task: RoundingTask) -> set[Decimal]:
        """Predicted wrong answers, excluding the correct answer."""
        try:
            raw = self.predict(task)
        except Exception:
            return set()
        correct = correct_answer(task)
        return {p for p in raw if p is not None and p != correct}


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _q(task: RoundingTask) -> Decimal:
    return quantum(task.value, task.mode, task.precision)


def _step(task: RoundingTask, steps: int) -> RoundingTask:
    """Shift the requested precision by `steps` (positive = coarser)."""
    if task.mode == "nearest":
        return RoundingTask(task.value, "nearest", Decimal(task.precision) * (Decimal(10) ** steps))
    new = int(task.precision) - steps  # fewer dp/sf = coarser
    if new < 0:
        raise ValueError("precision out of range")
    return RoundingTask(task.value, task.mode, new)


def _first_dropped_digit(task: RoundingTask) -> int:
    """The digit immediately after the rounding position (the deciding digit)."""
    q = _q(task)
    ratio = task.value / q
    frac = ratio - ratio.to_integral_value(rounding=ROUND_FLOOR)
    return int((frac * 10).to_integral_value(rounding=ROUND_FLOOR))


def _digit_at_position(task: RoundingTask) -> int:
    """The digit currently occupying the rounding position (in the floored value)."""
    q = _q(task)
    floored = floor_answer(task)
    return int((floored / q).to_integral_value(rounding=ROUND_FLOOR) % 10)


# ---------------------------------------------------------------------------
# the rules
# ---------------------------------------------------------------------------

def _rounds_down(task: RoundingTask) -> set[Decimal]:
    """1379 - always truncates at the requested precision."""
    return {floor_answer(task)}


def _rounds_up(task: RoundingTask) -> set[Decimal]:
    """1988 - always rounds away from zero at the requested precision."""
    return {ceil_answer(task)}


def _dp_instead_of_sf(task: RoundingTask) -> set[Decimal]:
    """739 - asked for significant figures, applies decimal places instead."""
    if task.mode != "sf":
        return set()
    return {correct_answer(RoundingTask(task.value, "dp", int(task.precision)))}


def _sf_instead_of_dp(task: RoundingTask) -> set[Decimal]:
    """1529 - asked for decimal places, applies significant figures instead."""
    if task.mode != "dp":
        return set()
    return {correct_answer(RoundingTask(task.value, "sf", int(task.precision)))}


def _leading_zero_significant(task: RoundingTask) -> set[Decimal]:
    """1876 - counts the leading zero(s) of a value < 1 as significant.

    Counting from the written digits rather than the first non-zero digit turns
    'k significant figures' into 'k-1 decimal places', which is why these answers
    collapse to 0 / 0.0.
    """
    if task.mode != "sf" or task.value.copy_abs() >= 1:
        return set()
    k = int(task.precision)
    return {correct_answer(RoundingTask(task.value, "dp", max(k - 1, 0)))}


def _down_when_deciding_digit_is_five(task: RoundingTask) -> set[Decimal]:
    """1402 - rounds down only in the boundary case where the next digit is 5."""
    if _first_dropped_digit(task) != 5:
        return set()
    return {floor_answer(task)}


def _no_carry_from_nine(task: RoundingTask) -> set[Decimal]:
    """1605 - rounds a 9 up but fails to carry into the digit on its left.

    Two observed manifestations:
      * the carry that should extend the magnitude is dropped (1000 -> 100);
      * the 9 in the rounding position becomes 0 with no carry (2426.9 -> 2426.0).
    """
    if _digit_at_position(task) != 9:
        return set()
    out: set[Decimal] = set()
    correct = correct_answer(task)
    if correct.copy_abs().adjusted() > task.value.copy_abs().adjusted():
        out.add(correct / 10)  # carry extended the magnitude and was dropped
    if task.mode == "dp":
        out.add(floor_answer(task) - 9 * _q(task))  # 9 zeroed in place
    return out


def _changes_multiple_place_values(task: RoundingTask) -> set[Decimal]:
    """2330 - rounds, but also alters a place value to the left.

    The misconception does not determine *which* place is disturbed, so the rule
    offers the plausible variants: a carry of one unit into any of the three
    places left of the rounding position, over both the correct and the truncated
    result. Its precision is expected to be lower than the crisp rules; POC-0
    reports that rather than hiding it.
    """
    q = _q(task)
    base = {correct_answer(task), floor_answer(task), ceil_answer(task)}
    return {b + bump for b in base for bump in (q, 10 * q, 100 * q)}


# How many place-value steps away from the requested precision the
# "wrong degree of accuracy" rules will consider. Bounded on purpose: the
# misconception names a category of place-value error, so a window is principled,
# whereas an unbounded search would match almost any numeral.
_DEGREE_WINDOW = 3


def _wrong_degree_of_accuracy(task: RoundingTask) -> set[Decimal]:
    """2392 / 1248 - rounds to a different degree of accuracy than requested.

    Two empirical findings drive this implementation, both reported by POC-0:

    1. The misses under a +/-1-step reading were *all* multi-step (e.g. 356958 to
       the nearest 100 answered 400000 - three steps coarser). The misconception
       names a category of place-value error, not a one-step slip, so the rule
       scans a bounded window of place values either side of the request.

    2. In Eedi these two labels ("rounds too much" / "rounds too little") are
       applied inconsistently - each appears on both coarser and finer answers,
       sometimes on the same item. They are therefore given the SAME predictions,
       which makes them permanently indistinguishable at T2 and yields genuine
       |set| > 1 ambiguity. That is a finding about the corpus, not a modelling
       shortcut; POC-4 measures the consequence.

    Breadth is bought at the cost of precision, which POC-0 quantifies.
    """
    out: set[Decimal] = set()
    for steps in range(-_DEGREE_WINDOW, _DEGREE_WINDOW + 1):
        if steps == 0:
            continue
        try:
            out.add(correct_answer(_step(task, steps)))
        except Exception:
            continue
    return out


def _dropped_placeholders(task: RoundingTask) -> set[Decimal]:
    """663 - rounds to significant figures but omits the placeholder zeros.

    e.g. 73975 to 1 s.f. is 70000; writing just '7' keeps the significant digit
    and discards the zeros that carry its place value.
    """
    if task.mode != "sf":
        return set()
    rounded = correct_answer(task)
    if rounded == 0:
        return set()
    # strip the trailing zeros that act as placeholders
    digits = rounded.normalize()
    exponent = digits.as_tuple().exponent
    if isinstance(exponent, int) and exponent > 0:
        return {Decimal(int(digits.scaleb(-exponent)))}
    return set()


def _rounds_to_power_of_ten_instead(task: RoundingTask) -> set[Decimal]:
    """1163 - does not accept rounding to multiples that are not powers of ten.

    e.g. asked for the nearest 20, rounds to the nearest 10 or 100 instead.
    """
    if task.mode != "nearest":
        return set()
    m = Decimal(task.precision)
    if m <= 0:
        return set()
    log = m.copy_abs().adjusted()
    if m == Decimal(10) ** log:  # already a power of ten
        return set()
    return {
        round_to(task.value, Decimal(10) ** log),
        round_to(task.value, Decimal(10) ** (log + 1)),
    }


def _zeros_not_counted_as_significant(task: RoundingTask) -> set[Decimal]:
    """539 - skips zeros when counting significant figures.

    e.g. 2.506710 to 3 s.f.: counting 2, 5, 6 (skipping the interior zero) keeps
    one digit too many and yields 2.507.
    """
    if task.mode != "sf":
        return set()
    k = int(task.precision)
    digits = [d for d in task.value.as_tuple().digits]
    # strip leading zeros, then count interior zeros inside the first k non-zeros
    while digits and digits[0] == 0:
        digits.pop(0)
    seen_nonzero = 0
    extra = 0
    for d in digits:
        if d == 0:
            if 0 < seen_nonzero < k:
                extra += 1
            continue
        seen_nonzero += 1
        if seen_nonzero >= k:
            break
    if extra == 0:
        return set()
    return {correct_answer(RoundingTask(task.value, "sf", k + extra))}


def _rounds_to_nearest_fifty_not_twenty(task: RoundingTask) -> set[Decimal]:
    """1861 - substitutes a familiar multiple for the one requested."""
    if task.mode != "nearest":
        return set()
    return {round_to(task.value, Decimal(50)), round_to(task.value, Decimal(20))}


RULES: tuple[Rule, ...] = (
    Rule(1379, "Rounds down instead of up", _rounds_down),
    Rule(1988, "Rounds up instead of down", _rounds_up),
    Rule(739, "Rounds to decimal places rather than significant figures", _dp_instead_of_sf),
    Rule(1529, "Rounds to significant figures rather than decimal places", _sf_instead_of_dp),
    Rule(1876, "Counts leading zero as a significant figure", _leading_zero_significant),
    Rule(1402, "Rounds down instead of up when next digit is 5",
         _down_when_deciding_digit_is_five),
    Rule(1605, "When rounding up from a 9, does not add one on to the digit to the left",
         _no_carry_from_nine),
    Rule(2330, "Rounds incorrectly by changing multiple place values",
         _changes_multiple_place_values,
         note="variant-generating; lower precision expected"),
    Rule(2392, "Rounds to the wrong degree of accuracy (rounds too much)",
         _wrong_degree_of_accuracy,
         note="indistinguishable from 1248 in Eedi labelling"),
    Rule(1248, "Rounds to the wrong degree of accuracy (rounds too little)",
         _wrong_degree_of_accuracy,
         note="indistinguishable from 2392 in Eedi labelling"),
    Rule(1861, "Rounds to nearest 50 not 20", _rounds_to_nearest_fifty_not_twenty),
    Rule(663, "Forgotten placeholders when rounding to significant figures",
         _dropped_placeholders),
    Rule(1163, "Does not understand you can round to numbers other than powers of 10",
         _rounds_to_power_of_ten_instead),
    Rule(539, "Does not understand the value of zeros as placeholders",
         _zeros_not_counted_as_significant),
)

_BY_ID = {r.misconception_id: r for r in RULES}


def rule_for(misconception_id: int) -> Rule | None:
    return _BY_ID.get(misconception_id)


@dataclass(frozen=True)
class T2Match:
    """Outcome of rule matching for one (item, answer) pair."""

    misconceptions: frozenset[int]
    kb_version: str = KB_VERSION

    @property
    def cardinality(self) -> int:
        return len(self.misconceptions)

    @property
    def is_unique(self) -> bool:
        """Only a unique match may license reuse (§1.3)."""
        return self.cardinality == 1

    @property
    def is_ambiguous(self) -> bool:
        return self.cardinality > 1

    @property
    def is_unsupported(self) -> bool:
        return self.cardinality == 0

    @property
    def routing(self) -> str:
        if self.is_unique:
            return "unique -> reuse eligible"
        if self.is_ambiguous:
            return "ambiguous -> DIFFERENTIATE"
        return "unsupported -> full inference / unknown"


def match_rules(task: RoundingTask | None, observed_answer: str) -> T2Match:
    """T2: which misconceptions' rules reproduce `observed_answer` on this item?

    Deterministic, no inference, shared across learners. Comparison is by value
    (T1 canonical equality), so `2426.0` and `2426` match.
    """
    observed = to_decimal(observed_answer)
    if task is None or observed is None:
        return T2Match(frozenset())
    hits = {
        rule.misconception_id
        for rule in RULES
        if any(observed == p for p in rule.predictions(task))
    }
    return T2Match(frozenset(hits))
