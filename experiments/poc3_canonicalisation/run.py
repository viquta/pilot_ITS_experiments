"""POC-3 - T1 canonicalisation: zero false-equivalence by construction.

Retires the risk that the zero-false-equivalence claim is not real or not
testable. T1 maps
(item_version, raw_answer) -> canonical form. It is shared across all learners, is
a pure function, and is claimed to have a **zero false-equivalence rate by
construction**.

Measured here on every answer string in Eedi:

  [A] Soundness  - do any two answers share a key while denoting different values?
                   (the false-equivalence rate; claimed zero)
  [B] Completeness - do any two answers denote the same value but get different
                   keys? (a missed equivalence; a cost, not an error)
  [C] Benefit    - how much representational variation actually collapses?
  [D] Limit      - a shared key does NOT imply a shared misconception.

    .venv/bin/python experiments/poc3_canonicalisation/run.py
"""
from __future__ import annotations

import pathlib
import sys
from collections import defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from components.canonicalise import canonical_key, to_fraction  # noqa: E402
from components.eedi_loader import distractors, load_items  # noqa: E402

DEMO = [
    # the canonical worked example
    (r"\( \frac{2}{4} \)", r"\( 0.5 \)", r"\( \frac{1}{2} \)"),
    # presentation variants that must collapse
    (r"\( 2426.0 \)", r"\( 2426 \)"),
    (r"\( 356,958 \)", r"\( 356958 \)"),
    (r"\( \mathbf{9 9 9 . 9 9 9} \)", r"\( 999.999 \)"),
    (r"\( 0.0 \)", r"\( 0 \)", r"\( -0 \)"),
    (r"\( 2 \frac{1}{5} \)", r"\( 2.2 \)"),
]


def demo() -> None:
    print("=" * 78)
    print("[0] WORKED EXAMPLES - representational variants collapse to one key")
    print("=" * 78)
    for group in DEMO:
        keys = {canonical_key(g) for g in group}
        status = "OK  " if len(keys) == 1 else "SPLIT"
        shown = "  ==  ".join(repr(g) for g in group)
        print(f"  {status} {shown}")
        print(f"        -> {sorted(keys)}")


def main() -> None:
    demo()

    items = load_items()
    answers: list[str] = []
    for item in items:
        answers.extend(item.options.values())
    unique_raw = sorted(set(answers))

    by_key: dict[str, set[str]] = defaultdict(set)
    for raw in unique_raw:
        by_key[canonical_key(raw)].add(raw)

    # ---- [A] soundness: same key => same value ----
    false_equiv = []
    for key, raws in by_key.items():
        values = {to_fraction(r) for r in raws}
        numeric = {v for v in values if v is not None}
        if len(numeric) > 1:
            false_equiv.append((key, sorted(raws)[:4], sorted(numeric)[:4]))
        # a numeric and a non-numeric answer must never share a key
        if numeric and None in values and key.startswith("n:"):
            false_equiv.append((key, sorted(raws)[:4], "mixed numeric/non-numeric"))

    # ---- [B] completeness: same value => same key ----
    by_value: dict[object, set[str]] = defaultdict(set)
    for raw in unique_raw:
        v = to_fraction(raw)
        if v is not None:
            by_value[v].add(raw)
    missed = [
        (v, sorted(raws))
        for v, raws in by_value.items()
        if len({canonical_key(r) for r in raws}) > 1
    ]

    print("\n" + "=" * 78)
    print("[A] SOUNDNESS - false-equivalence rate (the claim)")
    print("=" * 78)
    print(f"  distinct raw answer strings in corpus : {len(unique_raw)}")
    print(f"  distinct canonical keys               : {len(by_key)}")
    print(f"  keys grouping >1 raw string           : {sum(1 for v in by_key.values() if len(v) > 1)}")
    print(f"  FALSE EQUIVALENCES (different value, same key): {len(false_equiv)}")
    print(f"  T1 false-equivalence rate             : "
          f"{len(false_equiv)/len(by_key):.4%}  <- claimed 0 by construction")
    for key, raws, vals in false_equiv[:5]:
        print(f"    ! {key}: {raws} -> {vals}")

    print("\n" + "=" * 78)
    print("[B] COMPLETENESS - missed equivalences (a cost, not an error)")
    print("=" * 78)
    print(f"  values whose variants got >1 key: {len(missed)}")
    for v, raws in missed[:5]:
        print(f"    ~ {v}: {raws}")
    if not missed:
        print("  none: every value seen is canonicalised consistently.")
    print("  A missed equivalence loses a cache hit; it never causes a wrong hit.")
    print("  Soundness is what the safety claim rests on, and it is exact.")

    print("\n" + "=" * 78)
    print("[C] BENEFIT - representational variation actually collapsed")
    print("=" * 78)
    collapsed = len(unique_raw) - len(by_key)
    print(f"  raw strings eliminated by canonicalisation: {collapsed} "
          f"({collapsed/len(unique_raw):.1%})")
    biggest = sorted(by_key.items(), key=lambda kv: -len(kv[1]))[:5]
    for key, raws in biggest:
        print(f"    {key:<14} <- {len(raws)} variants e.g. {sorted(raws)[:3]}")

    print("\n" + "=" * 78)
    print("[D] LIMIT - what T1 does NOT establish")
    print("=" * 78)
    rows = [d for d in distractors(items) if not d.item.has_image]
    per_key_item: dict[tuple[int, str], set[int]] = defaultdict(set)
    for d in rows:
        per_key_item[(d.question_id, canonical_key(d.answer_text))].add(d.misconception_id)
    multi = {k: v for k, v in per_key_item.items() if len(v) > 1}
    print(f"  (item, canonical answer) pairs carrying >1 expert misconception: {len(multi)}")
    for (qid, key), mids in list(multi.items())[:4]:
        print(f"    qid={qid} key={key} -> misconceptions {sorted(mids)}")
    print("\n  Canonicalisation proves two answers are the same VALUE. It cannot prove")
    print("  two learners producing that value hold the same MISCONCEPTION: distinct")
    print("  erroneous procedures converge on identical output. Hence no zero-error")
    print("  claim for T3 diagnosis reuse - only for T1. POC-4 measures the ambiguity")
    print("  this creates; POC-9 shows an embedding cache losing even T1's guarantee.")


if __name__ == "__main__":
    main()
