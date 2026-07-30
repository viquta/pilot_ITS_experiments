"""hello eedi_loader: print one item with its options and expert labels.

    .venv/bin/python components/eedi_loader/hello.py
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from components.eedi_loader import (  # noqa: E402
    distractors,
    load_items,
    load_misconception_names,
)


def main() -> None:
    items = load_items()
    names = load_misconception_names()
    print(f"loaded {len(items)} questions, {len(names)} misconception names\n")

    # a text-only rounding item makes the structure easiest to read
    item = next(
        i for i in items
        if "rounded to the nearest" in i.question_text and not i.has_image
    )
    print(f"QuestionId : {item.question_id}")
    print(f"subject    : {item.subject_name}")
    print(f"construct  : {item.construct_name}")
    print(f"question   : {item.question_text}")
    print(f"correct    : option {item.correct_option} = {item.correct_answer}\n")
    print("options and expert misconception labels:")
    for opt, text in item.options.items():
        mid = item.misconceptions[opt]
        if opt == item.correct_option:
            print(f"  {opt}) {text:<22} <- CORRECT")
        else:
            label = f"[{mid}] {names[mid]}" if mid is not None else "(no expert label)"
            print(f"  {opt}) {text:<22} {label}")

    rows = distractors(items)
    print(f"\nlong form: {len(rows)} labelled distractor rows across the corpus")
    print("(this is the unit of analysis for POC-0 and POC-4)")


if __name__ == "__main__":
    main()
