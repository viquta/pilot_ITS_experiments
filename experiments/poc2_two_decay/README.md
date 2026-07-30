# POC-2 — Two-decay separation (principal design claim)

**Claim family:** belief/reuse mechanics · **De-risks:** the belief-vs-reuse separation
— *"learner state persists; cache validity expires"* (§3.2) — doesn't actually hold.

From a confidently-held misconception with **no further observations**, elapsed time is
stepped forward and two quantities are tracked:

- **belief** `p_t = pi + (p0 - pi) e^{-lambda_b dt}` → regresses toward baseline `pi_m`
- **reuse-confidence** `C_t = p_t e^{-lambda_c dt}` → decays toward **zero**

Reuse is permitted only while `C_t > tau` **and** the T2 match is unique.

```bash
.venv/bin/python experiments/poc2_two_decay/run.py     # table + writes two_decay.png
.venv/bin/python -m pytest experiments/poc2_two_decay/ # falsifiable criteria
```

**Result (`two_decay.png`):** reuse-confidence falls below `tau=0.6` at `dt≈1.9`, at
which point the belief is still `0.88` (baseline `0.15`). The cache has expired while the
learner state is still highly informative — exactly the design's claim. Tests also confirm
belief → baseline (not zero), reuse → zero, and that reuse expires strictly earlier than
belief loses half its information.

![two-decay separation](two_decay.png)
