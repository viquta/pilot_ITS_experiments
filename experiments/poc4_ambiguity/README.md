# POC-4 — T2 rule matching and the ambiguity rate

**Claim family:** belief/reuse mechanics + safety · **De-risks:** control-flow-by-set-cardinality
isn't implementable, and "ambiguity rate" isn't a real measurable quantity.

```bash
.venv/bin/python experiments/poc4_ambiguity/run.py   # tables + ambiguity.png
.venv/bin/python -m pytest experiments/poc4_ambiguity/
```

## Result: all three branches are real and load-bearing

134 parseable rounding episodes, 14-rule frozen KB:

| `\|set\|` | share | routing |
|---|---|---|
| 0 — unsupported | **15.7%** | full inference, else explicit unknown outcome |
| 1 — unique | **31.3%** | **reuse eligible** (given sufficient reuse-confidence) |
| >1 — ambiguous | **53.0%** | **DIFFERENTIATE** — reuse prohibited |

Ambiguity is neither vanishing nor total, which is what makes it useful: these are exactly
the episodes where a discriminating probe does real work. The unique-match rate is the
**ceiling on reuse** — no policy can cache more than 31.3% of episodes here, whatever the
threshold.

![ambiguity](ambiguity.png)

## Headline finding: reuse eligibility is bounded by *logical independence*, not rule count

Six of the 14 rules can **never** reach `|set| = 1` on this corpus. Two distinct causes:

- **Co-extensive rules.** MID 2392 / 1248 ("rounds too much" / "too little") are used
  interchangeably by the annotators, so no rule can separate them.
- **Subsumption.** MID 1402 ("rounds down when the next digit is 5") is a strict
  specialisation of 1379 ("rounds down"): wherever it applies, 1379 predicts the same
  answer. It never fires alone.

Removing just those two collision-prone rules moves the reuse ceiling from
**31.3% → 56.7% (+25.4pp)** with the unsupported rate unchanged.

**So adding a rule can *lower* the system's reuse eligibility** by creating new collisions.
Knowledge-base curation is therefore an **efficiency lever**, not merely a coverage
question — and a KB should be scored on the independence of its rules, not their count.
This bears directly on how many rules are worth authoring, and on how a knowledge
base should be scored.
Locked in as a test.
