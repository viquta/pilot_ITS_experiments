"""T1 canonicalisation: (item_version, raw_answer) -> canonical form (exposé §1.3).

Tier 1 of the reuse architecture. Shared across learners, a pure function, and
claimed to have a **zero false-equivalence rate by construction**: two answers
receive the same key only if they denote the same value.

The guarantee is deliberately narrow. Canonicalisation can prove that `2/4`,
`0.5` and `1/2` are the same *value*; it establishes nothing about whether two
learners producing that value hold the same *misconception*. Representational
equivalence is decidable here; diagnostic equivalence is not (§1.3). POC-9
contrasts this against an embedding cache, where even the representational
guarantee is lost.

Eedi answers arrive as LaTeX fragments, e.g.
    '\\( 630 \\)'                 -> 630
    '\\( \\mathbf{9 9 9 . 9 9 9} \\)' -> 999.999   (digits are space-separated)
    '\\( 356,958 \\)'             -> 356958       (thousands separators)
    '\\( 0.0 \\)'                 -> 0            (trailing zeros are not value-bearing)
Non-numeric answers ('Only Tom', '\\( -4 \\) and \\( 6 \\)') fall back to a
normalised string key and are never numerically equated with anything.
"""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from fractions import Fraction

# \mathbf{...}, \text{...}, \mathrm{...} etc: keep the inner content
_WRAPPER = re.compile(r"\\(?:mathbf|mathrm|text|textbf|boldsymbol|operatorname)\s*\{([^{}]*)\}")
_MATH_DELIMS = re.compile(r"\\[()\[\]]|\$")
_WHITESPACE = re.compile(r"\s+")


def strip_latex(raw: str) -> str:
    """Reduce a LaTeX answer fragment to bare content (still a string)."""
    s = str(raw)
    # unwrap formatting commands repeatedly (they can nest)
    for _ in range(4):
        new = _WRAPPER.sub(r"\1", s)
        if new == s:
            break
        s = new
    s = _MATH_DELIMS.sub(" ", s)
    s = s.replace("\\,", " ").replace("\\;", " ").replace("\\!", "").replace("~", " ")
    s = s.replace("{", " ").replace("}", " ")
    return _WHITESPACE.sub(" ", s).strip()


def to_decimal(raw: str) -> Decimal | None:
    """Parse a single numeric value, or None if the answer is not one number.

    Spaces *inside* a number are removed (Eedi bolds digits individually), as are
    thousands separators. A residue containing anything other than one signed
    decimal numeral yields None.
    """
    s = strip_latex(raw)
    if not s:
        return None
    s = s.replace(" ", "").replace(",", "")
    s = s.replace("\u2212", "-")  # unicode minus
    if not re.fullmatch(r"[+-]?(?:\d+\.?\d*|\.\d+)", s):
        return None
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def is_numeric(raw: str) -> bool:
    return to_fraction(raw) is not None


# \frac{a}{b}, optionally preceded by a whole part (mixed number: 2 \frac{1}{5})
_FRACTION = re.compile(
    r"^(?P<whole>[+-]?\d+)?\s*\\d?frac\s*\{\s*(?P<num>[+-]?\d+)\s*\}\s*"
    r"\{\s*(?P<den>[+-]?\d+)\s*\}$"
)


def to_fraction(raw: str) -> Fraction | None:
    """Parse a single exact numeric value: decimal, fraction, or mixed number.

    Using Fraction rather than Decimal makes the equivalences the exposé cites
    (§1.3) exact and terminating: 2/4, 0.5 and 1/2 all reduce to the same value,
    and 1/3 is represented without rounding.

    Symbolic fractions (\\frac{3}{2x}) are deliberately NOT parsed - they are not
    a single number and must not be numerically equated with anything.
    """
    decimal_value = to_decimal(raw)
    if decimal_value is not None:
        return Fraction(decimal_value)

    s = strip_latex(str(raw))
    # strip_latex removes braces, so re-read the fraction from the raw text
    compact = _WHITESPACE.sub("", str(raw))
    compact = re.sub(r"\\[()\[\]]|\$", "", compact)
    compact = re.sub(r"\\(?:mathbf|mathrm|text|textbf|boldsymbol)", "", compact)
    match = _FRACTION.match(compact)
    if not match:
        return None
    den = int(match.group("den"))
    if den == 0:
        return None
    value = Fraction(int(match.group("num")), den)
    whole = match.group("whole")
    if whole is not None:
        w = int(whole)
        # a mixed number carries the sign of its whole part
        value = Fraction(w) + (value if w >= 0 else -value)
    return value if s else value


def canonical_key(raw: str) -> str:
    """Canonical form used as a cache key.

    Numeric answers collapse to an exact reduced fraction, so trailing-zero,
    separator, decimal-vs-fraction and mixed-number variants share a key.
    Non-numeric answers get a lowercased, whitespace-collapsed string key,
    prefixed to keep the numeric and string spaces disjoint.
    """
    value = to_fraction(raw)
    if value is None:
        return "s:" + _WHITESPACE.sub(" ", strip_latex(raw).lower()).strip()
    return f"n:{value.numerator}/{value.denominator}"
