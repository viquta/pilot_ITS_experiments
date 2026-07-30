# Eedi corpus — drop files here

The corpus-dependent experiments (POC-0/3/4/5/6/9) read the Eedi *"Mining Misconceptions
in Mathematics"* dataset from this folder. The CSVs are **not committed** (see `.gitignore`)
and must be obtained from Kaggle directly.

## Citation

> Jules King, L Burleigh, Simon Woodhead, Panagiota Kon, Perpetual Baffour, Scott Crossley,
> Walter Reade, and Maggie Demkin. *Eedi - Mining Misconceptions in Mathematics.*
> https://kaggle.com/competitions/eedi-mining-misconceptions-in-mathematics, 2024. Kaggle.

## Licence — CC BY-NC 4.0

The dataset is licensed under
[Creative Commons Attribution-NonCommercial 4.0 International](https://creativecommons.org/licenses/by-nc/4.0/).
Practical consequences for this repository:

| Term | How it is honoured here |
|---|---|
| **BY** — attribution | Cited above, in the root [README](../../README.md), and in [POC_PROGRAM.md](../../POC_PROGRAM.md) |
| **NC** — non-commercial | Used only for non-commercial academic research (a bachelor's thesis and its pilot) |
| indicate changes | Derived material is listed below |
| no redistribution here | `data/eedi/*.csv` is gitignored; the files are never committed or republished |

**Derived material in this repository:** an executable rule library keyed on Eedi
`MisconceptionId`s, short quoted misconception names used as labels in code and reports, a
deterministic dev/held-out split of the question set, and aggregate statistics computed over
the corpus. No question text or answer options are reproduced in bulk — only individual
worked examples in tests and documentation.

If this work is ever published or distributed, re-check the current Kaggle competition rules
and dataset licence, since the NonCommercial term constrains reuse.

## Get it

1. Kaggle → competition **`eedi-mining-misconceptions-in-mathematics`** → Data tab
   (`https://www.kaggle.com/competitions/eedi-mining-misconceptions-in-mathematics/data`),
   or via CLI once authenticated:
   ```bash
   kaggle competitions download -c eedi-mining-misconceptions-in-mathematics -p data/eedi/
   unzip -o data/eedi/eedi-mining-misconceptions-in-mathematics.zip -d data/eedi/
   ```
2. Ensure these two files land directly in `data/eedi/`:
   - **`train.csv`** — the labelled diagnostic questions
   - **`misconception_mapping.csv`** — `MisconceptionId → MisconceptionName`

## Expected schema (what the loader will rely on)

`train.csv` (one row per question):

| column | meaning |
|---|---|
| `QuestionId` | item id |
| `ConstructId`, `ConstructName` | fine-grained skill |
| `SubjectId`, `SubjectName` | topic |
| `CorrectAnswer` | one of `A`/`B`/`C`/`D` |
| `QuestionText` | stem |
| `AnswerAText`..`AnswerDText` | the four options |
| `MisconceptionAId`..`MisconceptionDId` | expert misconception label per option (blank for the correct one; may be blank for distractors too) |

`misconception_mapping.csv`: `MisconceptionId`, `MisconceptionName`.

The `(item, wrong-answer) → MisconceptionId` labels are the expert ground truth the POC
program builds executable rules and the simulator against.
