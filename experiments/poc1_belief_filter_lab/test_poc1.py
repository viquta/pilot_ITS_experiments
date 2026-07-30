"""POC-1 success criteria as falsifiable tests (exposé §2.2, §3.2)."""
from __future__ import annotations

from components.belief_filter import BeliefFilter, MisconceptionParams


def test_repeated_expression_raises_belief() -> None:
    params = MisconceptionParams()
    bf = BeliefFilter(params)
    beliefs = [bf.p]
    for _ in range(4):
        beliefs.append(bf.observe(True))
    # strictly increasing, and well above the baseline after evidence
    assert all(b < a for b, a in zip(beliefs, beliefs[1:]))
    assert beliefs[-1] > 0.9


def test_correct_answer_does_not_zero_belief() -> None:
    params = MisconceptionParams()
    bf = BeliefFilter(params)
    for _ in range(4):
        bf.observe(True)
    high = bf.p
    after_correct = bf.observe(False)
    # a single non-expression lowers belief but leaves it substantial
    assert after_correct < high
    assert after_correct > 0.5  # NOT collapsed toward zero


def test_recurrence_is_possible() -> None:
    """After remediation suppresses belief, later expression must raise it again
    (non-monotonic). Impossible under monotone-mastery BKT."""
    params = MisconceptionParams()
    bf = BeliefFilter(params)
    for _ in range(4):
        bf.observe(True)
    bf.observe(False, remediation_event=True)
    suppressed = bf.observe(False)
    recurred = bf.observe(True)
    recurred = bf.observe(True)
    assert recurred > suppressed


def test_theta_recur_gives_positive_floor_from_zero() -> None:
    """From certainty of not-held, one prediction step still admits recurrence."""
    params = MisconceptionParams(theta_recur=0.05)
    bf = BeliefFilter(params, belief=0.0)
    # observing a (rare) expression from p=0 must yield a positive belief
    assert bf.observe(True) > 0.0


def test_express_must_exceed_mimic() -> None:
    import pytest

    with pytest.raises(ValueError):
        MisconceptionParams(theta_express=0.2, theta_mimic=0.3)
