# POC-3 — T1 canonicalisation: zero false-equivalence

**Claim family:** efficiency + reuse safety · **De-risks:** the "zero false-equivalence by
construction" claim isn't real or isn't testable.

```bash
.venv/bin/python experiments/poc3_canonicalisation/run.py
.venv/bin/python -m pytest experiments/poc3_canonicalisation/
```

## Result: the claim holds, measured on the real corpus

| Metric | Value |
|---|---|
| distinct raw answer strings | 4,123 |
| distinct canonical keys | 3,957 |
| **T1 false-equivalence rate** | **0.0000%** (0 of 3,957 keys) |
| missed equivalences (same value, different key) | 0 |
| raw strings collapsed | 166 (4.0%) |

The canonical example works exactly: `2/4`, `0.5` and `1/2` all reduce to `n:1/2`
(keys are exact reduced fractions, so `1/3` needs no rounding). `n:1/2` alone absorbs 9
corpus variants, including `\frac{11}{22}`.

Soundness rests on a deliberate refusal: **symbolic** fractions like `\frac{3}{2x}` are not
a single number, so they never enter the numeric key space at all. Numeric and string keys
are kept disjoint.

## The limit — and why it matters

Canonicalisation proves two answers are the same **value**. It cannot prove that two
learners producing that value hold the same **misconception**. That is not a hypothetical:
in this corpus **3 `(item, canonical answer)` pairs carry two different expert
misconception labels** — the same wrong answer on the same item, diagnosed differently by
the annotators.

This is exactly why a zero-error claim is defensible for T1 only, and why the T3
false-hit rate has to be treated as an empirical quantity expected to be non-zero. POC-4 measures the ambiguity that
follows; POC-9 shows an embedding cache losing even T1's guarantee.

**Distinction worth keeping:** soundness (no false hit) and completeness (no missed hit)
are different properties. A missed equivalence costs a cache hit; a false equivalence
corrupts a diagnosis. Only the first is negotiable.
