"""POC-3 success criteria: T1 soundness (exposé §1.3)."""
from __future__ import annotations

from collections import defaultdict

import pytest

from components.canonicalise import canonical_key, is_numeric, to_fraction
from components.eedi_loader import DATA_DIR, load_items


def test_exposes_own_example_collapses() -> None:
    """The exposé cites 2/4, 0.5 and 1/2 as one value (§1.3)."""
    keys = {canonical_key(x) for x in (r"\( \frac{2}{4} \)", r"\( 0.5 \)", r"\( \frac{1}{2} \)")}
    assert len(keys) == 1


@pytest.mark.parametrize(
    "group",
    [
        (r"\( 2426.0 \)", r"\( 2426 \)"),
        (r"\( 356,958 \)", r"\( 356958 \)"),
        (r"\( \mathbf{9 9 9 . 9 9 9} \)", r"\( 999.999 \)"),
        (r"\( 0.0 \)", r"\( 0 \)", r"\( -0 \)"),
        (r"\( 2 \frac{1}{5} \)", r"\( 2.2 \)"),
        (r"\( +3 \)", r"\( 3 \)", r"\( 3.00 \)"),
    ],
)
def test_presentation_variants_share_a_key(group) -> None:
    assert len({canonical_key(g) for g in group}) == 1


def test_different_values_never_share_a_key() -> None:
    distinct = [r"\( 0.5 \)", r"\( 0.05 \)", r"\( 5 \)", r"\( -0.5 \)", r"\( \frac{1}{3} \)"]
    assert len({canonical_key(d) for d in distinct}) == len(distinct)


def test_symbolic_fractions_are_not_numeric() -> None:
    """\\frac{3}{2x} is not a single number and must never be equated numerically."""
    assert not is_numeric(r"\( \frac{3}{2 x} \)")
    assert to_fraction(r"\( \frac{3}{2 x} \)") is None
    assert canonical_key(r"\( \frac{3}{2 x} \)").startswith("s:")


def test_numeric_and_string_keyspaces_are_disjoint() -> None:
    assert canonical_key(r"\( 5 \)").startswith("n:")
    assert canonical_key("Only Tom").startswith("s:")


def test_division_by_zero_is_not_numeric() -> None:
    assert to_fraction(r"\( \frac{1}{0} \)") is None


@pytest.mark.skipif(not (DATA_DIR / "train.csv").exists(), reason="Eedi corpus not present")
def test_zero_false_equivalence_over_whole_corpus() -> None:
    """THE claim: no two answers denoting different values share a canonical key."""
    answers: set[str] = set()
    for item in load_items():
        answers.update(item.options.values())

    by_key: dict[str, set[str]] = defaultdict(set)
    for raw in answers:
        by_key[canonical_key(raw)].add(raw)

    for key, raws in by_key.items():
        values = {to_fraction(r) for r in raws}
        numeric = {v for v in values if v is not None}
        assert len(numeric) <= 1, f"false equivalence at {key}: {raws}"
        if key.startswith("n:"):
            assert None not in values, f"numeric key {key} shared with a non-numeric answer"


@pytest.mark.skipif(not (DATA_DIR / "train.csv").exists(), reason="Eedi corpus not present")
def test_canonicalisation_is_complete_on_corpus_values() -> None:
    """Same value => same key (a missed equivalence costs a hit, but shouldn't happen)."""
    by_value: dict[object, set[str]] = defaultdict(set)
    for item in load_items():
        for raw in item.options.values():
            v = to_fraction(raw)
            if v is not None:
                by_value[v].add(raw)
    for value, raws in by_value.items():
        assert len({canonical_key(r) for r in raws}) == 1, f"{value} split across keys: {raws}"
