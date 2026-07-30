"""Reuse-eligibility: the entitlement to skip diagnostic inference.

This is deliberately a SEPARATE quantity from belief. The design's principal
claim is "learner state persists; cache validity expires". Concretely:

  * belief regresses toward the population baseline (belief.age / age_belief);
  * reuse-confidence decays toward ZERO.

Inference is skipped only when reuse-confidence exceeds a threshold tau AND the
T2 rule match is unique (|set| = 1). lambda_c and tau are POLICY parameters
(swept in the closed-loop policy sweep, POC-7); lambda_b is a fixed model parameter.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .belief import MisconceptionParams, age_belief


@dataclass(frozen=True)
class ReusePolicy:
    """Policy knobs governing reuse. Swept in the closed-loop sweep (POC-7)."""

    tau: float = 0.60       # reuse-confidence threshold to permit a skip
    lambda_c: float = 0.20  # reuse-confidence decay rate (toward zero)

    def __post_init__(self) -> None:
        if not 0.0 <= self.tau <= 1.0:
            raise ValueError(f"tau must be in [0, 1], got {self.tau}")
        if self.lambda_c < 0:
            raise ValueError("lambda_c must be non-negative")


def reuse_confidence(
    anchor_belief: float,
    dt: float,
    policy: ReusePolicy,
    params: MisconceptionParams,
) -> float:
    """C_t = p_t * exp(-lambda_c * dt), where p_t is the belief aged over dt.

    Reuse-confidence therefore decays on TWO counts as time passes without an
    observation: the underlying belief regresses toward baseline, and the extra
    exp(-lambda_c*dt) factor drives the entitlement toward zero. It thus expires
    strictly faster than the belief loses information.
    """
    if dt < 0:
        raise ValueError("dt must be non-negative")
    aged = age_belief(anchor_belief, dt, params.baseline, params.lambda_b)
    return aged * math.exp(-policy.lambda_c * dt)


def reuse_permitted(reuse_conf: float, unique_match: bool, policy: ReusePolicy) -> bool:
    """Skip inference iff C_t > tau AND the T2 rule match is unique.

    Ambiguous (|set| > 1) or unsupported (|set| = 0) matches are never reusable;
    that routing is the caller's responsibility (see the T2 rule engine).
    """
    return bool(unique_match) and reuse_conf > policy.tau
