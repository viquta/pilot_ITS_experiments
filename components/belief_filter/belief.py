"""BKT-inspired two-state belief filter over a single misconception.

This is NOT Bayesian Knowledge Tracing applied unchanged. The latent object is
"the learner holds misconception m", not "the skill is mastered", and the
conditional probabilities are redefined:

  * The observable event is O_t = 1 meaning "the response exhibits the ERROR
    SIGNATURE of m", not "the answer is correct". BKT's slip/guess therefore do
    not carry over with their original semantics.
  * A misconception can be suppressed and later recur, so the model is
    non-monotonic (theta_recur has no counterpart in standard BKT).
  * A correct response does not prove the misconception is absent, only that it
    was not expressed on that item (encoded via theta_express < 1).

Two dynamics are kept deliberately separate:
  * observe(): discrete Bayes filter update on an episode observation.
  * age(dt):   continuous regression of belief toward the population baseline
               between observations. This encodes loss of evidence influence,
               NOT the claim that misconceptions resolve with elapsed time.

Reuse-confidence (the entitlement to skip inference) is a DIFFERENT quantity and
lives in reuse.py, so that "learner state persists" and "cache validity expires"
are never conflated.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class MisconceptionParams:
    """Redefined observation + transition parameters for one misconception.

    Defaults are placeholder mid-range values for this pilot. A serious study
    would source them from published ranges and run a sensitivity sweep rather
    than fixing them at a point estimate.
    """

    theta_express: float = 0.85  # P(O=1 | M=1): signature shown when held (< 1)
    theta_mimic: float = 0.10    # P(O=1 | M=0): signature shown when NOT held (slip/guess coincidence)
    theta_remediate: float = 0.70  # P(M=0 next | M=1, remediation followed by passed verification)
    theta_recur: float = 0.05    # P(M=1 next | M=0): spontaneous recurrence (no BKT counterpart)
    baseline: float = 0.15       # population prevalence pi_m the belief regresses toward
    lambda_b: float = 0.05       # belief ageing rate (fixed model param; sensitivity-analysed)

    def __post_init__(self) -> None:
        probs = (
            "theta_express",
            "theta_mimic",
            "theta_remediate",
            "theta_recur",
            "baseline",
        )
        for name in probs:
            value = getattr(self, name)
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be in [0, 1], got {value}")
        if self.theta_express <= self.theta_mimic:
            raise ValueError(
                "theta_express must exceed theta_mimic, otherwise the error "
                "signature carries no diagnostic information"
            )
        if self.lambda_b < 0:
            raise ValueError("lambda_b must be non-negative")


def age_belief(anchor_belief: float, dt: float, baseline: float, lambda_b: float) -> float:
    """Regress a belief toward the population baseline (pure function).

    p_t = pi + (p_anchor - pi) * exp(-lambda_b * dt)

    A high belief falls toward the base rate rather than toward zero, and a low
    belief rises toward it: uncertainty increases in both directions, which is
    the epistemically correct behaviour when no observation is made.
    """
    if dt < 0:
        raise ValueError("dt must be non-negative")
    return baseline + (anchor_belief - baseline) * math.exp(-lambda_b * dt)


class BeliefFilter:
    """Belief p_t = P(M_t = 1) maintained by Bayes filtering over the HMM above."""

    def __init__(self, params: MisconceptionParams, belief: float | None = None):
        self.params = params
        self.p = params.baseline if belief is None else float(belief)
        if not 0.0 <= self.p <= 1.0:
            raise ValueError("belief must be in [0, 1]")

    def _predict(self, remediation_event: bool) -> float:
        """Transition step. A misconception persists unless remediated; it may
        recur spontaneously from the not-held state with probability theta_recur."""
        pr = self.params
        stay_held = (1.0 - pr.theta_remediate) if remediation_event else 1.0
        return self.p * stay_held + (1.0 - self.p) * pr.theta_recur

    def observe(self, signature_present: bool, remediation_event: bool = False) -> float:
        """One Bayes filter update. `signature_present` is O_t; set
        `remediation_event` when this episode followed remediation + passed
        verification (the strongest invalidation signal)."""
        pr = self.params
        prior = self._predict(remediation_event)
        if signature_present:
            like_held, like_not = pr.theta_express, pr.theta_mimic
        else:
            like_held, like_not = 1.0 - pr.theta_express, 1.0 - pr.theta_mimic
        num = like_held * prior
        denom = num + like_not * (1.0 - prior)
        self.p = num / denom if denom > 0 else prior
        return self.p

    def age(self, dt: float) -> float:
        """Regress the stored belief toward baseline over elapsed time dt."""
        self.p = age_belief(self.p, dt, self.params.baseline, self.params.lambda_b)
        return self.p
