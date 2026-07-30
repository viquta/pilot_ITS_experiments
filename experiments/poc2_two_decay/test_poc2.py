"""POC-2 success criteria as falsifiable tests (exposé §3.2)."""
from __future__ import annotations

from components.belief_filter import (
    MisconceptionParams,
    ReusePolicy,
    age_belief,
    reuse_confidence,
    reuse_permitted,
)

PARAMS = MisconceptionParams()
POLICY = ReusePolicy()
ANCHOR = 0.95


def test_belief_regresses_to_baseline_not_zero() -> None:
    far = age_belief(ANCHOR, dt=500.0, baseline=PARAMS.baseline, lambda_b=PARAMS.lambda_b)
    assert abs(far - PARAMS.baseline) < 1e-3  # -> baseline, not zero


def test_reuse_confidence_decays_to_zero() -> None:
    far = reuse_confidence(ANCHOR, dt=500.0, policy=POLICY, params=PARAMS)
    assert far < 1e-3  # -> zero


def test_reuse_expires_while_belief_still_informative() -> None:
    """The core separation: find the dt where reuse drops below tau, and show the
    belief there is still far above baseline (state persists; cache expired)."""
    dt = 0.0
    while reuse_confidence(ANCHOR, dt, POLICY, PARAMS) > POLICY.tau:
        dt += 0.05
        assert dt < 100, "reuse never expired"
    belief_here = age_belief(ANCHOR, dt, PARAMS.baseline, PARAMS.lambda_b)
    # cache just expired, yet belief is still much closer to 'held' than to baseline
    assert belief_here - PARAMS.baseline > 0.4
    assert not reuse_permitted(reuse_confidence(ANCHOR, dt, POLICY, PARAMS), True, POLICY)


def test_gate_requires_unique_match() -> None:
    # high confidence but ambiguous/unsupported match must NOT permit reuse
    high_conf = reuse_confidence(ANCHOR, dt=0.0, policy=POLICY, params=PARAMS)
    assert high_conf > POLICY.tau
    assert reuse_permitted(high_conf, unique_match=True, policy=POLICY)
    assert not reuse_permitted(high_conf, unique_match=False, policy=POLICY)


def test_reuse_expires_before_belief_loses_information() -> None:
    """Reuse-confidence must cross tau strictly earlier than belief falls halfway
    to baseline, i.e. the entitlement expires faster than the evidence ages."""
    half = PARAMS.baseline + (ANCHOR - PARAMS.baseline) / 2

    def cross(fn, thr):
        dt = 0.0
        while fn(dt) > thr:
            dt += 0.01
            if dt > 500:
                return None
        return dt

    reuse_cross = cross(lambda dt: reuse_confidence(ANCHOR, dt, POLICY, PARAMS), POLICY.tau)
    belief_cross = cross(lambda dt: age_belief(ANCHOR, dt, PARAMS.baseline, PARAMS.lambda_b), half)
    assert reuse_cross is not None and belief_cross is not None
    assert reuse_cross < belief_cross
