"""POC-4 success criteria: T2 cardinality drives routing (exposé §1.3)."""
from __future__ import annotations

from collections import Counter

import pytest

from components.eedi_loader import DATA_DIR, distractors, load_items
from components.rule_engine import match_rules, parse_rounding_item

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "train.csv").exists(), reason="Eedi corpus not present"
)


def _matched():
    out = []
    for d in distractors(load_items()):
        if d.item.has_image:
            continue
        task = parse_rounding_item(d.item.question_text)
        if task is None:
            continue
        out.append(match_rules(task, d.answer_text))
    return out


def test_all_three_branches_occur() -> None:
    """Routing is only meaningful if every branch is actually taken."""
    ms = _matched()
    card = Counter(m.cardinality for m in ms)
    assert card[0] > 0, "no unsupported episodes"
    assert card[1] > 0, "no unique matches"
    assert sum(v for k, v in card.items() if k > 1) > 0, "no ambiguous episodes"


def test_ambiguity_rate_is_substantial_and_not_total() -> None:
    """Ambiguity must be a real signal: neither vanishing nor everything."""
    ms = _matched()
    ambiguous = sum(1 for m in ms if m.is_ambiguous)
    rate = ambiguous / len(ms)
    assert 0.15 < rate < 0.85, f"implausible ambiguity rate {rate:.1%}"


def test_routing_labels_are_mutually_exclusive() -> None:
    for m in _matched():
        flags = [m.is_unique, m.is_ambiguous, m.is_unsupported]
        assert sum(flags) == 1


def test_only_unique_matches_are_reuse_eligible() -> None:
    """The gate's precondition: ambiguous and unsupported never license reuse."""
    for m in _matched():
        if m.is_unique:
            assert "reuse eligible" in m.routing
        else:
            assert "reuse eligible" not in m.routing


def test_kb_version_travels_with_the_match() -> None:
    """T2's cache key includes kb_version, so a rule change invalidates entries."""
    m = _matched()[0]
    assert m.kb_version


def test_trimming_collision_prone_rules_raises_reuse_ceiling() -> None:
    """FINDING: reuse eligibility is bounded by the rules' logical independence.

    1402 is subsumed by 1379, and 1248 is co-extensive with 2392. Removing those
    two must *increase* the unique-match rate - i.e. adding rules can lower it.
    """
    import components.rule_engine.rules as rules_mod

    before = _matched()
    unique_before = sum(1 for m in before if m.is_unique) / len(before)

    original = rules_mod.RULES
    try:
        rules_mod.RULES = tuple(
            r for r in original if r.misconception_id not in (1402, 1248)
        )
        after = _matched()
        unique_after = sum(1 for m in after if m.is_unique) / len(after)
    finally:
        rules_mod.RULES = original

    assert unique_after > unique_before, (
        f"expected trimming to raise the reuse ceiling; "
        f"got {unique_before:.1%} -> {unique_after:.1%}"
    )
