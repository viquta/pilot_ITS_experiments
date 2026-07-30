# POC-0 — Eedi rule-authorability spike

**Claim family:** foundation · **De-risks:** misconceptions can't be made *executable*,
which would collapse the whole T2 premise (and the simulator with it).

```bash
.venv/bin/python experiments/poc0_rule_authorability/run.py
.venv/bin/python -m pytest experiments/poc0_rule_authorability/
```

## Verdict: viable, with a scope caveat

**Yes — misconceptions in this domain are executable as rules.** 12 of 14 rules reproduce
the expert-labelled distractor on a majority of applicable items; 7 are validated on ≥4
rows, several at 93–100%. Precision is 86.7% (of rows where any rule fired, that fraction
included the row's own expert label).

## Findings that matter for the thesis

**1. A *global* rule library is not viable; rules must be template-scoped.**
Eedi has 4,370 labelled distractor rows over 1,604 misconceptions — a mean of **2.7 rows
per misconception** — and 34% of rows reference a figure that no executable rule can parse.
The same MisconceptionId also spans heterogeneous item forms (MID 2316 appears in
circle-equation, quadratic-formula, square-root *and* inequality items). Rules are
therefore scoped to a **parseable item template within a construct**. The chosen slice
(subjects matching "Round") yields 134 parseable rows over 25 misconceptions.

**2. The exposé's §5 scope target needs revising.** "10–15 *carefully validated*
misconceptions" cannot be met inside one construct slice: at ≥4 validating rows per rule,
one slice supports ~7. Reaching 10–15 validated rules requires **either** several
item-template parsers (more slices) **or** explicitly accepting thin per-rule evidence.
Worth settling before Phase 4.

**3. Two expert labels are mutually indistinguishable.** MID 2392 ("rounds too much") and
1248 ("rounds too little") are applied inconsistently — each appears on both coarser and
finer answers, sometimes on the same item. They are given identical predictions and so are
permanently ambiguous at T2. This is a property of the corpus, not a modelling shortcut.

**4. Rule subsumption blocks unique identification** (architectural, generalises beyond
Eedi). MID 1402 ("rounds down when the next digit is 5") is a strict *specialisation* of
1379 ("rounds down"): on all 28 applicable items its predictions are a subset of 1379's, so
it never fires alone. **A misconception whose rule subsumes another's can never reach
|set| = 1, and so can never license reuse — it always requires a discriminating probe.**
The reuse-eligible fraction of a knowledge base is therefore bounded by its rules'
*logical independence*, not just their count. Locked in as a test.

## Method note

Rules were authored on a deterministic dev split and frozen (`KB_VERSION`) before the
held-out split was scored — the exposé's held-out-authoring countermeasure (§3.5). Rules
never predict the correct answer (asserted over the slice): a misconception rule must
explain a *wrong* answer to license a diagnosis.
