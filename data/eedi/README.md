# Eedi corpus — drop files here

The corpus-dependent experiments (POC-0/3/4/5/6/9) read the Eedi *"Mining Misconceptions
in Mathematics"* dataset from this folder. The CSVs are **not committed** (Kaggle licence;
see `.gitignore`).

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
