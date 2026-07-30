"""hello belief_filter: watch one belief move as evidence arrives.

    .venv/bin/python components/belief_filter/hello.py
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from components.belief_filter import BeliefFilter, MisconceptionParams  # noqa: E402


def main() -> None:
    params = MisconceptionParams()
    bf = BeliefFilter(params)  # starts at the population baseline

    # (label, signature_present, remediation_event)
    sequence = [
        ("start (baseline)", None, False),
        ("expressed error", True, False),
        ("expressed error", True, False),
        ("expressed error", True, False),
        ("correct answer", False, False),  # note: belief drops but does NOT hit 0
        ("expressed error", True, False),
        ("remediate + verify pass", False, True),
        ("correct answer", False, False),
    ]

    print(f"params: {params}\n")
    print(f"{'step':<26}{'belief P(holds m)':>18}")
    print("-" * 44)
    for label, obs, remediate in sequence:
        if obs is None:
            p = bf.p
        else:
            p = bf.observe(obs, remediation_event=remediate)
        print(f"{label:<26}{p:>18.4f}")

    print(
        "\nNote: the 'correct answer' step lowers but never zeroes the belief — a "
        "correct response only means the error was not expressed, not that the "
        "misconception is gone (theta_express < 1)."
    )


if __name__ == "__main__":
    main()
