# POC-1 — BKT-inspired belief filter lab

**Claim family:** belief/reuse mechanics · **De-risks:** the redefined HMM math (§3.2)
doesn't update sensibly.

Feeds scripted observation sequences to one `BeliefFilter` and shows three properties
that separate a *misconception* latent from standard mastery-BKT:

1. repeated expression drives belief up;
2. a correct answer lowers belief but **does not** collapse it to zero (`theta_express < 1`);
3. **suppression then recurrence** — remediation drives belief down, later expression
   raises it again (non-monotonic; impossible under monotone-mastery BKT).

```bash
.venv/bin/python experiments/poc1_belief_filter_lab/run.py     # printed trajectories
.venv/bin/python -m pytest experiments/poc1_belief_filter_lab/ # falsifiable criteria
```

**Result:** all criteria hold. E.g. after 4 expressions belief = 0.999; one correct
answer only lowers it to 0.996; after remediation (0.02) two later expressions recover
it to 0.86.
