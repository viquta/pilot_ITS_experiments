"""Load the Eedi corpus into item / distractor records.

Eedi ("Mining Misconceptions in Mathematics") ships one row per diagnostic
question with four options and, for each *wrong* option, an expert
MisconceptionId. Those (item, wrong-answer) -> misconception labels are the
ground truth the POC programme builds executable rules and the simulator against.

The long form produced here — one `Distractor` per labelled wrong option — is the
unit of analysis for POC-0 (rule reproduction) and POC-4 (T2 set cardinality).
"""
from __future__ import annotations

import hashlib
import pathlib
import re
from dataclasses import dataclass

import pandas as pd

DATA_DIR = pathlib.Path(__file__).resolve().parents[2] / "data" / "eedi"
OPTIONS = ("A", "B", "C", "D")
_IMAGE_REF = re.compile(r"!\[")


@dataclass(frozen=True)
class Item:
    question_id: int
    construct_name: str
    subject_name: str
    question_text: str
    correct_option: str
    options: dict[str, str]
    misconceptions: dict[str, int | None]

    @property
    def correct_answer(self) -> str:
        return self.options[self.correct_option]

    @property
    def has_image(self) -> bool:
        """Items referencing a figure cannot be parsed by executable rules."""
        return bool(_IMAGE_REF.search(self.question_text)) or any(
            _IMAGE_REF.search(v) for v in self.options.values()
        )


@dataclass(frozen=True)
class Distractor:
    """One wrong option carrying an expert misconception label."""

    item: Item
    option: str
    answer_text: str
    misconception_id: int

    @property
    def question_id(self) -> int:
        return self.item.question_id


def _clean(text: object) -> str:
    return " ".join(str(text).split())


def load_items(data_dir: pathlib.Path | None = None) -> list[Item]:
    path = (data_dir or DATA_DIR) / "train.csv"
    if not path.exists():
        raise FileNotFoundError(
            f"Eedi train.csv not found at {path}. See data/eedi/README.md for how to obtain it."
        )
    frame = pd.read_csv(path)
    items: list[Item] = []
    for row in frame.itertuples(index=False):
        options = {opt: _clean(getattr(row, f"Answer{opt}Text")) for opt in OPTIONS}
        miscon: dict[str, int | None] = {}
        for opt in OPTIONS:
            raw = getattr(row, f"Misconception{opt}Id")
            miscon[opt] = None if pd.isna(raw) else int(raw)
        items.append(
            Item(
                question_id=int(row.QuestionId),
                construct_name=str(row.ConstructName),
                subject_name=str(row.SubjectName),
                question_text=_clean(row.QuestionText),
                correct_option=str(row.CorrectAnswer).strip(),
                options=options,
                misconceptions=miscon,
            )
        )
    return items


def load_misconception_names(data_dir: pathlib.Path | None = None) -> dict[int, str]:
    path = (data_dir or DATA_DIR) / "misconception_mapping.csv"
    if not path.exists():
        raise FileNotFoundError(
            f"misconception_mapping.csv not found at {path}. See data/eedi/README.md."
        )
    frame = pd.read_csv(path)
    return {int(r.MisconceptionId): str(r.MisconceptionName) for r in frame.itertuples(index=False)}


def distractors(items: list[Item], labelled_only: bool = True) -> list[Distractor]:
    """Melt items to one record per wrong option (labelled ones by default)."""
    out: list[Distractor] = []
    for item in items:
        for opt in OPTIONS:
            if opt == item.correct_option:
                continue
            mid = item.misconceptions.get(opt)
            if labelled_only and mid is None:
                continue
            out.append(
                Distractor(
                    item=item,
                    option=opt,
                    answer_text=item.options[opt],
                    misconception_id=-1 if mid is None else mid,
                )
            )
    return out


def dev_holdout_split(
    items: list[Item], holdout_fraction: float = 0.5, salt: str = "poc0"
) -> tuple[list[Item], list[Item]]:
    """Deterministic split by QuestionId hash.

    Rules are authored on the dev split, then frozen before being evaluated on
    the holdout — the exposé's held-out-authoring countermeasure against
    closed-loop evaluation (§3.5). Hashing (rather than shuffling) keeps the
    split stable across runs and machines without storing an index.
    """
    if not 0.0 < holdout_fraction < 1.0:
        raise ValueError("holdout_fraction must be in (0, 1)")
    dev: list[Item] = []
    hold: list[Item] = []
    threshold = holdout_fraction * (2**32)
    for item in items:
        digest = hashlib.sha256(f"{salt}:{item.question_id}".encode()).digest()
        bucket = int.from_bytes(digest[:4], "big")
        (hold if bucket < threshold else dev).append(item)
    return dev, hold
