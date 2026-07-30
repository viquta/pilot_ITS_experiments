"""Parse Eedi rounding items into an executable task, and round correctly.

An executable misconception rule needs a *structured* item, not prose. This
module recognises the rounding-question templates that occur in Eedi and reduces
them to `RoundingTask(value, mode, precision)`. Items it cannot parse are
genuinely unsupported: they route to |set| = 0 in the T2 architecture (§1.3)
rather than being force-fitted.

Templates recognised (all text-only):
    What is \\( 637 \\) rounded to the nearest \\( 10 \\) ?        -> nearest, 10
    What is \\( 90.682 \\) rounded to the nearest integer?         -> dp, 0
    What is \\( 989.989 \\) rounded to the nearest ten?            -> nearest, 10
    Round this number to \\( 1 \\) significant figure: \\( 73975 \\) -> sf, 1
    \\( 0.095643 \\) What is this number rounded to \\( 1 \\) s.f.? -> sf, 1
    \\( 154.1762 \\) to \\( 1 \\) decimal place is.                -> dp, 1
    What is \\( 3.5163 \\) rounded to \\( 2 \\) decimal places?    -> dp, 2

Deliberately NOT parsed (they are meta-questions about rounding, not rounding
tasks): "Tom and Katie are arguing...", "A number n has been rounded to ... what
is the largest n", "Two different numbers are equal to ...".
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, Decimal
from typing import Literal

from components.canonicalise import strip_latex

Mode = Literal["nearest", "dp", "sf"]

# number words used for "to the nearest ten/hundred/..."
_WORD_MULTIPLES = {
    "ten": Decimal(10),
    "hundred": Decimal(100),
    "thousand": Decimal(1000),
    "ten thousand": Decimal(10000),
    "hundred thousand": Decimal(100000),
    "million": Decimal(1000000),
}
_WORD_COUNTS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}

_NUM = r"[+-]?\d[\d,\s]*(?:\.[\d\s]+)?"
_META = re.compile(
    r"(?i)(arguing|tom and katie|jo and paul|two different numbers|"
    r"has been rounded to|which of the numbers|cannot represent|"
    r"significant figure in the number|largest|smallest|upper bound|lower bound)"
)


@dataclass(frozen=True)
class RoundingTask:
    """A parsed rounding item: round `value` to `precision` under `mode`."""

    value: Decimal
    mode: Mode
    precision: Decimal | int  # multiple for 'nearest'; digit count for 'dp'/'sf'

    def __str__(self) -> str:  # pragma: no cover - display helper
        return f"round({self.value}, {self.mode}={self.precision})"


def _num(text: str) -> Decimal | None:
    """Parse a numeral that may contain spaces (bolded digits) or commas."""
    cleaned = text.replace(" ", "").replace(",", "")
    try:
        return Decimal(cleaned)
    except Exception:
        return None


def parse_rounding_item(question_text: str) -> RoundingTask | None:
    """Return a RoundingTask, or None when the item is not a rounding computation."""
    text = strip_latex(question_text)
    if _META.search(text):
        return None
    # Some items state the task without the word "round"
    # (e.g. "\( 154.1762 \) to \( 1 \) decimal place is."), so accept either the
    # verb or an explicit precision phrase.
    if not re.search(r"(?i)round|decimal place|significant figure|nearest", text):
        return None

    # --- precision: significant figures ---
    m = re.search(r"(?i)(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s*"
                  r"significant\s*figure", text)
    sf = None
    if m:
        tok = m.group(1).lower()
        sf = int(tok) if tok.isdigit() else _WORD_COUNTS.get(tok)

    # --- precision: decimal places ---
    m = re.search(r"(?i)(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s*"
                  r"decimal\s*place", text)
    dp = None
    if m:
        tok = m.group(1).lower()
        dp = int(tok) if tok.isdigit() else _WORD_COUNTS.get(tok)

    # --- precision: nearest <numeral> / nearest <word> / nearest integer ---
    nearest: Decimal | None = None
    as_integer = False
    m = re.search(rf"(?i)nearest\s*({_NUM})", text)
    if m:
        nearest = _num(m.group(1))
    if nearest is None:
        m = re.search(r"(?i)nearest\s+(ten thousand|hundred thousand|ten|hundred|thousand|million)",
                      text)
        if m:
            nearest = _WORD_MULTIPLES[m.group(1).lower()]
    if nearest is None and re.search(r"(?i)nearest\s+(integer|whole number)", text):
        as_integer = True

    # the value being rounded: the first standalone numeral that is not the precision
    consumed = set()
    for tok in (sf, dp):
        if tok is not None:
            consumed.add(Decimal(tok))
    if nearest is not None:
        consumed.add(nearest)

    value: Decimal | None = None
    for raw in re.findall(rf"{_NUM}", text):
        cand = _num(raw)
        if cand is None:
            continue
        if cand in consumed:
            consumed.discard(cand)  # skip one occurrence of each precision numeral
            continue
        value = cand
        break
    if value is None:
        return None

    if sf is not None:
        return RoundingTask(value, "sf", sf)
    if dp is not None:
        return RoundingTask(value, "dp", dp)
    if as_integer:
        return RoundingTask(value, "dp", 0)
    if nearest is not None and nearest > 0:
        return RoundingTask(value, "nearest", nearest)
    return None


# --------------------------------------------------------------------------
# rounding primitives (Decimal, positive-value domain as found in the corpus)
# --------------------------------------------------------------------------

def quantum(task_value: Decimal, mode: Mode, precision: Decimal | int) -> Decimal:
    """The size of the unit being rounded to."""
    if mode == "nearest":
        return Decimal(precision)
    if mode == "dp":
        return Decimal(1).scaleb(-int(precision))
    if mode == "sf":
        if task_value == 0:
            return Decimal(1)
        exponent = task_value.copy_abs().adjusted()  # floor(log10(|v|))
        return Decimal(1).scaleb(exponent - int(precision) + 1)
    raise ValueError(f"unknown mode {mode!r}")


def round_to(value: Decimal, q: Decimal, rounding: str = ROUND_HALF_UP) -> Decimal:
    """Round `value` to the nearest multiple of `q` under the given strategy."""
    if q <= 0:
        raise ValueError("quantum must be positive")
    return (value / q).to_integral_value(rounding=rounding) * q


def correct_answer(task: RoundingTask) -> Decimal:
    """The pedagogically correct result (half-up, as UK school convention)."""
    return round_to(task.value, quantum(task.value, task.mode, task.precision), ROUND_HALF_UP)


def floor_answer(task: RoundingTask) -> Decimal:
    return round_to(task.value, quantum(task.value, task.mode, task.precision), ROUND_FLOOR)


def ceil_answer(task: RoundingTask) -> Decimal:
    return round_to(task.value, quantum(task.value, task.mode, task.precision), ROUND_CEILING)
