"""POC-2 - Two-decay separation demo (the principal design claim).

"Learner state persists; cache validity expires" (exposé §3.2). Starting from a
confidently-held misconception with NO further observations, we step elapsed time
forward and track two quantities:

  * belief  p_t = pi + (p0 - pi) e^{-lambda_b dt}   -> regresses toward baseline pi
  * reuse   C_t = p_t e^{-lambda_c dt}              -> decays toward ZERO

Inference may be reused only while C_t > tau AND the T2 match is unique. The point
of the demo: reuse expires quickly while the belief stays highly informative, so
the system stops *acting on stored evidence without re-checking* long before it
forgets what it learned about the learner.

    .venv/bin/python experiments/poc2_two_decay/run.py

Writes two_decay.png next to this script.
"""
from __future__ import annotations

import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from components.belief_filter import (  # noqa: E402
    MisconceptionParams,
    ReusePolicy,
    age_belief,
    reuse_confidence,
    reuse_permitted,
)

HERE = pathlib.Path(__file__).resolve().parent


def compute(anchor: float = 0.95, dt_max: float = 40.0, n: int = 400):
    params = MisconceptionParams()
    policy = ReusePolicy()
    dts = np.linspace(0.0, dt_max, n)
    belief = np.array([age_belief(anchor, dt, params.baseline, params.lambda_b) for dt in dts])
    reuse = np.array([reuse_confidence(anchor, dt, policy, params) for dt in dts])
    return dts, belief, reuse, params, policy


def first_crossing(dts, values, threshold) -> float | None:
    for dt, v in zip(dts, values):
        if v < threshold:
            return float(dt)
    return None


def main() -> None:
    dts, belief, reuse, params, policy = compute()

    reuse_expires_at = first_crossing(dts, reuse, policy.tau)
    belief_at_expiry = float(np.interp(reuse_expires_at, dts, belief)) if reuse_expires_at else None

    print(f"params: {params}")
    print(f"policy: {policy}")
    print(f"\nanchor belief at last observation: 0.95, baseline pi_m = {params.baseline}")
    print(f"{'dt':>6}{'belief':>12}{'reuse C':>12}{'reuse permitted (unique match)':>34}")
    print("-" * 64)
    for dt in (0, 1, 2, 3, 5, 10, 20, 40):
        b = age_belief(0.95, dt, params.baseline, params.lambda_b)
        c = reuse_confidence(0.95, dt, policy, params)
        perm = reuse_permitted(c, unique_match=True, policy=policy)
        print(f"{dt:>6}{b:>12.4f}{c:>12.4f}{str(perm):>34}")

    print("\n--- separation summary ---")
    print(f"reuse-confidence falls below tau={policy.tau} at dt ~= {reuse_expires_at:.2f}")
    print(f"at that moment the belief is still {belief_at_expiry:.3f} (baseline is {params.baseline})")
    print("=> the cache has expired while the learner state is still highly informative.")
    print(f"gate also requires a unique T2 match: reuse_permitted(C=0.9, unique=False) = "
          f"{reuse_permitted(0.9, unique_match=False, policy=policy)}")

    # plot
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(dts, belief, label="belief  p_t  (regresses to baseline)", color="#2563eb", lw=2)
    ax.plot(dts, reuse, label="reuse-confidence  C_t  (decays to zero)", color="#dc2626", lw=2)
    ax.axhline(params.baseline, ls=":", color="#2563eb", alpha=0.6, label=f"baseline pi_m = {params.baseline}")
    ax.axhline(policy.tau, ls="--", color="#dc2626", alpha=0.6, label=f"reuse threshold tau = {policy.tau}")
    if reuse_expires_at is not None:
        ax.axvline(reuse_expires_at, color="#6b7280", alpha=0.7)
        ax.annotate(
            f"reuse expires\n(dt={reuse_expires_at:.1f}, belief still {belief_at_expiry:.2f})",
            xy=(reuse_expires_at, policy.tau),
            xytext=(reuse_expires_at + 4, 0.75),
            arrowprops=dict(arrowstyle="->", color="#6b7280"),
            fontsize=9,
        )
    ax.set_xlabel("elapsed time since last observation (dt)")
    ax.set_ylabel("probability")
    ax.set_title("POC-2: learner state persists; cache validity expires")
    ax.set_ylim(0, 1)
    ax.legend(loc="upper right", fontsize=9)
    fig.tight_layout()
    out = HERE / "two_decay.png"
    fig.savefig(out, dpi=130)
    print(f"\nsaved plot -> {out}")


if __name__ == "__main__":
    main()
