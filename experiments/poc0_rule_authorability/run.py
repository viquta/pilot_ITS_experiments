"""POC-0 - Eedi rule-authorability spike.

Retires the foundational risk: can expert-labelled misconceptions be expressed as
EXECUTABLE rules that reproduce the labelled distractor? Everything downstream
(T2 matching, the simulator, the reuse gate) presupposes this.

Reports three things:

  [A] Corpus structure - why a *global* rule library is not viable, and how the
      tractable slice was chosen. This is a finding in its own right.
  [B] Rule reproduction on a frozen held-out split (the success criterion).
  [C] Precision - do the rules also avoid explaining answers they should not?

Rules are authored against the dev split and frozen (KB_VERSION) before the
held-out split is scored: the exposé's held-out-authoring countermeasure (§3.5).

    .venv/bin/python experiments/poc0_rule_authorability/run.py
"""
from __future__ import annotations

import pathlib
import sys
from collections import Counter, defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from components.eedi_loader import (  # noqa: E402
    dev_holdout_split,
    distractors,
    load_items,
    load_misconception_names,
)
from components.rule_engine import (  # noqa: E402
    KB_VERSION,
    RULES,
    correct_answer,
    match_rules,
    parse_rounding_item,
    rule_for,
)
from components.canonicalise import to_decimal  # noqa: E402

SLICE_PATTERN = "Round"  # subjects containing this word


def corpus_structure(items, names) -> None:
    all_d = distractors(items)
    with_img = [d for d in all_d if d.item.has_image]
    per_mid = Counter(d.misconception_id for d in all_d)
    print("=" * 78)
    print("[A] CORPUS STRUCTURE - why rules must be template-scoped")
    print("=" * 78)
    print(f"  questions                       : {len(items)}")
    print(f"  labelled distractor rows        : {len(all_d)}")
    print(f"  distinct misconceptions labelled: {len(per_mid)}")
    print(f"  mean rows per misconception     : {len(all_d)/len(per_mid):.2f}")
    print(f"  rows referencing a figure       : {len(with_img)} ({len(with_img)/len(all_d):.1%})"
          "  <- unparseable by executable rules")
    print("\n  => With ~2.7 labelled rows per misconception spread over heterogeneous item")
    print("     forms, one rule per misconception across the whole corpus is not viable.")
    print("     Rules are therefore scoped to a parseable ITEM TEMPLATE within a construct.")

    rnd_items = [i for i in items if SLICE_PATTERN.lower() in i.subject_name.lower()]
    rnd_d = [d for d in distractors(rnd_items) if not d.item.has_image]
    parseable = [d for d in rnd_d if parse_rounding_item(d.item.question_text) is not None]
    print(f"\n  chosen slice: subjects matching {SLICE_PATTERN!r}")
    print(f"    items={len(rnd_items)}  img-free labelled rows={len(rnd_d)}"
          f"  distinct misconceptions={len({d.misconception_id for d in rnd_d})}")
    print(f"    rows on a PARSEABLE rounding template: {len(parseable)} "
          f"({len(parseable)/len(rnd_d):.1%})")
    print("    (the remainder are meta-questions about rounding - genuinely unsupported)")


def reproduction(items, names, label: str) -> dict[int, tuple[int, int]]:
    """For each misconception with a rule, count reproduced / applicable rows."""
    rows = [d for d in distractors(items) if not d.item.has_image]
    stats: dict[int, tuple[int, int]] = {}
    per_mid_rows: dict[int, list] = defaultdict(list)
    for d in rows:
        task = parse_rounding_item(d.item.question_text)
        if task is None:
            continue
        per_mid_rows[d.misconception_id].append((d, task))

    for rule in RULES:
        applicable = per_mid_rows.get(rule.misconception_id, [])
        if not applicable:
            continue
        hit = 0
        for d, task in applicable:
            observed = to_decimal(d.answer_text)
            if observed is None:
                continue
            if any(observed == p for p in rule.predictions(task)):
                hit += 1
        stats[rule.misconception_id] = (hit, len(applicable))
    return stats


MIN_EVIDENCE = 4  # rows needed before a rule counts as validated rather than indicative


def print_reproduction(stats, names, title) -> tuple[int, int]:
    """Print a reproduction table. Returns (validated, indicative) counts.

    A rule is *validated* only if it reproduces >50% of at least MIN_EVIDENCE
    rows. Rules passing on 1-3 rows are reported separately as *indicative*:
    1/1 is not evidence, and with a corpus mean of 2.7 rows per misconception
    that distinction matters.
    """
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)
    print(f"  {'mid':>5}  {'repro':>11}  {'rate':>6}  {'evidence':>9}  misconception")
    print("  " + "-" * 74)
    validated = indicative = 0
    for mid, (hit, total) in sorted(stats.items(), key=lambda kv: -kv[1][1]):
        rate = hit / total if total else 0.0
        ok = rate > 0.5
        strong = total >= MIN_EVIDENCE
        if ok and strong:
            flag, evid = "PASS", "validated"
            validated += 1
        elif ok:
            flag, evid = "pass", "thin"
            indicative += 1
        else:
            flag, evid = "----", "validated" if strong else "thin"
        print(f"  {mid:>5}  {hit:>4}/{total:<6}  {rate:>5.0%}  {evid:>9}  {flag}  {names[mid][:44]}")
    return validated, indicative


def precision(items) -> tuple[int, int]:
    """Of the (row, rule) hits, how many land on the row's OWN expert label?

    A rule firing on a row labelled with a different misconception is not
    necessarily wrong - two procedures can produce the same answer, which is the
    ambiguity POC-4 measures - but the rate bounds how sharp the library is.
    """
    rows = [d for d in distractors(items) if not d.item.has_image]
    own = other = 0
    for d in rows:
        task = parse_rounding_item(d.item.question_text)
        if task is None:
            continue
        m = match_rules(task, d.answer_text)
        if not m.misconceptions:
            continue
        if d.misconception_id in m.misconceptions:
            own += 1
        else:
            other += 1
    return own, other


def main() -> None:
    items = load_items()
    names = load_misconception_names()
    corpus_structure(items, names)

    dev, hold = dev_holdout_split(items)
    print(f"\n  deterministic split: dev={len(dev)} items, held-out={len(hold)} items")
    print(f"  frozen knowledge base: {KB_VERSION} ({len(RULES)} rules)")

    dev_stats = reproduction(dev, names, "dev")
    hold_stats = reproduction(hold, names, "held-out")

    print_reproduction(dev_stats, names, "[B1] REPRODUCTION - dev split (rules authored here)")
    hold_valid, hold_thin = print_reproduction(
        hold_stats, names, "[B2] REPRODUCTION - HELD-OUT split (the success criterion)"
    )

    # combined, since per-misconception held-out counts are small
    all_stats = reproduction(items, names, "all")
    all_valid, all_thin = print_reproduction(
        all_stats, names, "[B3] REPRODUCTION - full slice (all rounding items)"
    )

    own, other = precision(items)
    print("\n" + "=" * 78)
    print("[C] PRECISION")
    print("=" * 78)
    total = own + other
    print(f"  rows where a rule fired            : {total}")
    print(f"  ... hit the row's own expert label : {own} ({own/total:.1%})")
    print(f"  ... hit only another misconception : {other} ({other/total:.1%})")
    print("  (the second group is mostly genuine ambiguity: distinct procedures")
    print("   converging on the same answer - measured directly in POC-4)")

    print("\n" + "=" * 78)
    print("VERDICT")
    print("=" * 78)
    print(f"  rules in frozen KB                       : {len(RULES)}")
    print(f"  held-out : validated={hold_valid}  indicative(thin)={hold_thin}"
          f"  -> total passing={hold_valid + hold_thin}")
    print(f"  full slice: validated={all_valid}  indicative(thin)={all_thin}"
          f"  -> total passing={all_valid + all_thin}")
    core = all_valid + all_thin >= 10
    print(f"\n  [1] Are misconceptions executable as rules?  "
          f"{'YES' if all_valid >= 5 else 'UNCLEAR'}")
    print(f"      {all_valid} rules validated on >={MIN_EVIDENCE} rows, several at 90-100%.")
    print(f"  [2] >=10 executable rules in one slice?      {'MET' if core else 'NOT MET'}")
    print(f"      {all_valid + all_thin} rules pass, but only {all_valid} on >={MIN_EVIDENCE} rows.")
    print("\n  FINDING FOR THE THESIS: the exposé's scope (§5) assumes 10-15 *carefully")
    print("  validated* misconceptions. Eedi averages 2.7 labelled rows per misconception,")
    print("  so a single construct slice cannot supply >=4 validating rows for 10+ rules.")
    print("  Reaching that target requires either additional item-template parsers")
    print("  (several slices) or explicitly accepting thin per-rule evidence.")


if __name__ == "__main__":
    main()
