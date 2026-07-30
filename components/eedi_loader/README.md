# component: eedi_loader

**This loads the corpus.** Eedi ships one row per diagnostic question with four options
and, for each *wrong* option, an expert `MisconceptionId`. Those
`(item, wrong-answer) → misconception` labels are the ground truth everything else is
built against.

- `load_items()` → `Item` records (stem, four options, correct option, per-option labels)
- `distractors(items)` → long form: one `Distractor` per labelled wrong option — the unit
  of analysis for POC-0 (rule reproduction) and POC-4 (T2 cardinality)
- `Item.has_image` → items referencing a figure; executable rules cannot parse these (34%
  of labelled rows)
- `dev_holdout_split()` → deterministic hash split by QuestionId, so rules can be authored
  on dev and frozen before held-out scoring (exposé §3.5)

Needs `data/eedi/train.csv` + `misconception_mapping.csv` — see [data/eedi/README.md](../../data/eedi/README.md).

```bash
.venv/bin/python components/eedi_loader/hello.py
```
