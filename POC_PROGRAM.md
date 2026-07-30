# Proof-of-Concept Program — Persistent Misconception Model as Diagnosis Cache

This branch (`poc/misconception-cache`) hosts a set of small, falsifiable experiments that
probe one design idea: **a persistent, probabilistic misconception model that doubles as a
cache over earlier diagnostic inference.** Each experiment tests one load-bearing claim and
runs in seconds–minutes on synthetic learners and the Eedi corpus, with no human data and
no paid inference (local Gemma via Ollama).

This is exploratory pilot work. Nothing here is a deliverable for any formal project, and
the experiment set is not a plan of record — several exist specifically to find out that an
idea does *not* work.

## Layout

```
components/    minimal standalone primitives — one concept each, with a hello.py demo
experiments/   composed POC-0..9 that import components/ and emit evidence (tables/plots/tests)
data/eedi/     the Eedi corpus (gitignored; see below) — real schema, synthetic fixture until then
MCP_Experiments/ , Agent_experiments/   KEPT as pedagogical reference (calculus MCP, hello agent)
```

## Status

| # | Experiment | Claim family | State | Headline |
|---|---|---|---|---|
| gallery | belief_filter, canonicalise, eedi_loader, rule_engine | — | ✅ built | |
| 0 | Eedi loader + executable rules | foundation | ✅ **met** | 12/14 rules reproduce; 7 validated ≥4 rows |
| 1 | BKT-inspired belief filter lab | belief/reuse | ✅ pass | recurrence works; correct answer ≠ belief 0 |
| 2 | **Two-decay separation** | belief/reuse | ✅ pass | reuse expires at dt≈1.9, belief still 0.88 |
| 3 | T1 canonicalisation | efficiency + safety | ✅ pass | **0.0000%** false-equivalence over 4,123 answers |
| 4 | **T2 rule-matching / ambiguity rate** | belief/reuse + safety | ✅ pass | 31.3% unique / 53.0% ambiguous / 15.7% unsupported |
| 5 | Deterministic learner simulator | staleness | ⬜ | |
| 6 | Mini replay benchmark A/B/C | efficiency | ⬜ | |
| 7 | **Closed-loop staleness + trade-off** | staleness (primary) | ⬜ | |
| 8 | Stateful-MCP vertical slice | end-to-end loop | ⬜ | |
| 9 | pgvector semantic cache vs symbolic | efficiency + safety | ⬜ | |

Minimal high-signal path: **0 → 2 → 4 → 7** (3 of 4 done). Test suite: 57 passing.

## Findings so far

1. **Rules must be item-template scoped, not per-misconception.** Eedi averages 2.7 labelled
   rows per misconception and 34% of rows reference a figure. A global rule library is not
   viable (POC-0).
2. **A target of 10–15 validated misconceptions needs more than one slice.** One construct
   slice supports ~7 rules at ≥4 validating rows. Reaching 10–15 needs several template
   parsers or explicit acceptance of thin evidence (POC-0).
3. **Reuse eligibility is bounded by rules' logical independence, not their count.** Removing
   2 collision-prone rules raised the reuse ceiling 31.3% → 56.7%. Adding rules can *lower*
   it. KB curation is an efficiency lever (POC-4).
4. **Same canonical answer ≠ same misconception, empirically.** 3 `(item, answer)` pairs carry
   two different expert labels — so value equality cannot stand in for diagnostic
   equality (POC-3).

## Running

```bash
# any component demo
.venv/bin/python components/belief_filter/hello.py

# any experiment
.venv/bin/python experiments/poc2_two_decay/run.py

# all falsifiable criteria
.venv/bin/python -m pytest experiments/ -q
```

## Environment notes

- Python venv at `.venv/` (numpy, matplotlib, pandas, `mcp`, `openai-agents`, pytest).
- Local LLM: **`gemma4:12b`** via Ollama (`http://localhost:11434`), reusing the wiring in
  `Agent_experiments/hello_agent.py`. Embeddings for POC-9 available via `nomic-embed-text`.
- **Eedi corpus** ("Mining Misconceptions in Mathematics") is a Kaggle-auth download and is
  not committed. Place `train.csv` + `misconception_mapping.csv` in `data/eedi/`.

## Corpus attribution

> Jules King, L Burleigh, Simon Woodhead, Panagiota Kon, Perpetual Baffour, Scott Crossley,
> Walter Reade, and Maggie Demkin. *Eedi - Mining Misconceptions in Mathematics.*
> https://kaggle.com/competitions/eedi-mining-misconceptions-in-mathematics, 2024. Kaggle.

Licensed [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/); used for
non-commercial academic research. All reported rates in this document are computed over that
corpus. See [data/eedi/README.md](data/eedi/README.md) for licence terms and the list of
derived material.
