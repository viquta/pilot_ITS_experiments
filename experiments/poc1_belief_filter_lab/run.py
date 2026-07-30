"""POC-1 - BKT-inspired belief filter lab.

Retires the risk that the redefined HMM math (exposé §3.2) does not update
sensibly. Prints three scripted trajectories, each demonstrating one property
that standard BKT would get wrong for a *misconception* latent:

  1. repeated expression drives belief up (but not to a certainty, due to mimic);
  2. a correct answer lowers belief WITHOUT collapsing it to zero;
  3. suppression-then-recurrence: remediation lowers belief, later expression
     raises it again (non-monotonic, impossible under monotone-mastery BKT).

    .venv/bin/python experiments/poc1_belief_filter_lab/run.py
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from components.belief_filter import BeliefFilter, MisconceptionParams  # noqa: E402


def _table(title: str, steps: list[tuple[str, float]]) -> None:
    print(f"\n{title}")
    print(f"{'step':<28}{'belief P(holds m)':>18}")
    print("-" * 46)
    for label, p in steps:
        print(f"{label:<28}{p:>18.4f}")


def trajectory_rising(params: MisconceptionParams) -> list[tuple[str, float]]:
    bf = BeliefFilter(params)
    out = [("start (baseline)", bf.p)]
    for _ in range(4):
        out.append(("expressed error", bf.observe(True)))
    return out


def trajectory_correct_does_not_zero(params: MisconceptionParams) -> list[tuple[str, float]]:
    bf = BeliefFilter(params)
    for _ in range(4):
        bf.observe(True)
    out = [("after 4 expressions", bf.p)]
    out.append(("one correct answer", bf.observe(False)))
    return out


def trajectory_recurrence(params: MisconceptionParams) -> list[tuple[str, float]]:
    bf = BeliefFilter(params)
    for _ in range(4):
        bf.observe(True)
    out = [("after 4 expressions", bf.p)]
    out.append(("remediate + verify pass", bf.observe(False, remediation_event=True)))
    out.append(("correct answer", bf.observe(False)))
    out.append(("expressed error again", bf.observe(True)))  # recurrence
    out.append(("expressed error again", bf.observe(True)))
    return out


def main() -> None:
    params = MisconceptionParams()
    print(f"params: {params}")
    _table("[1] repeated expression -> belief rises", trajectory_rising(params))
    _table("[2] a correct answer does NOT zero the belief", trajectory_correct_does_not_zero(params))
    _table("[3] suppression then recurrence (non-monotonic)", trajectory_recurrence(params))


if __name__ == "__main__":
    main()
