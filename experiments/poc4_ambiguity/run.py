"""POC-4 - T2 rule matching and the ambiguity rate.

Retires the risk that control-flow-by-set-cardinality is not implementable and
that "ambiguity rate" is not a real, measurable quantity (exposé §1.3).

T2 maps (item_version, canonical_answer, kb_version) -> the SET of misconceptions
whose executable rules reproduce the answer. Its cardinality decides control flow:

    |set| = 1  unique      -> reuse eligible (given sufficient reuse-confidence)
    |set| > 1  ambiguous   -> reuse PROHIBITED, route to DIFFERENTIATE
    |set| = 0  unsupported -> full inference, else explicit unknown outcome

Ambiguity is therefore not a cache failure: it identifies exactly the episodes
where diagnostic reasoning is genuinely required. This experiment measures how
often each branch is taken, and - the architectural point - shows that the
reuse-eligible fraction is bounded by the rules' LOGICAL INDEPENDENCE, not their
count.

    .venv/bin/python experiments/poc4_ambiguity/run.py

Writes ambiguity.png next to this script.
"""
from __future__ import annotations

import pathlib
import sys
from collections import Counter, defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from components.eedi_loader import (  # noqa: E402
    distractors,
    load_items,
    load_misconception_names,
)
from components.rule_engine import (  # noqa: E402
    KB_VERSION,
    RULES,
    match_rules,
    parse_rounding_item,
    rule_for,
)

HERE = pathlib.Path(__file__).resolve().parent


def collect(items):
    """Match every parseable rounding row and bucket by cardinality."""
    out = []
    for d in distractors(items):
        if d.item.has_image:
            continue
        task = parse_rounding_item(d.item.question_text)
        if task is None:
            continue
        out.append((d, task, match_rules(task, d.answer_text)))
    return out


def main() -> None:
    items = load_items()
    names = load_misconception_names()
    matched = collect(items)
    total = len(matched)

    card = Counter(m.cardinality for _, _, m in matched)
    unique = card[1]
    unsupported = card[0]
    ambiguous = total - unique - unsupported

    print("=" * 78)
    print("[A] T2 SET CARDINALITY - the routing distribution")
    print("=" * 78)
    print(f"  knowledge base : {KB_VERSION} ({len(RULES)} rules)")
    print(f"  episodes (parseable rounding rows): {total}\n")
    print(f"  {'|set|':>6}  {'count':>6}  {'share':>7}  routing")
    print("  " + "-" * 66)
    for k in sorted(card):
        share = card[k] / total
        if k == 0:
            route = "unsupported -> full inference / unknown outcome"
        elif k == 1:
            route = "unique      -> REUSE ELIGIBLE"
        else:
            route = "ambiguous   -> DIFFERENTIATE (reuse prohibited)"
        print(f"  {k:>6}  {card[k]:>6}  {share:>6.1%}  {route}")
    print("\n  headline rates:")
    print(f"    unique-match rate (reuse ceiling) : {unique/total:>6.1%}")
    print(f"    AMBIGUITY rate                    : {ambiguous/total:>6.1%}")
    print(f"    unsupported rate                  : {unsupported/total:>6.1%}")
    print("\n  => Ambiguity is not rare, and it is not a defect: these are precisely")
    print("     the episodes where a discriminating probe does real work.")

    print("\n" + "=" * 78)
    print("[B] WHAT AMBIGUITY IS MADE OF")
    print("=" * 78)
    sets = Counter(tuple(sorted(m.misconceptions)) for _, _, m in matched if m.is_ambiguous)
    print(f"  {'n':>4}  misconception set")
    print("  " + "-" * 70)
    for s, c in sets.most_common(8):
        print(f"  {c:>4}  {list(s)}")
        for mid in s:
            print(f"        [{mid}] {names[mid][:60]}")
    print("\n  The dominant pair (2392, 1248) is the corpus-labelling collision found in")
    print("  POC-0: 'rounds too much' / 'rounds too little' are used interchangeably,")
    print("  so no rule can separate them. (1379, 1402) is the subsumption case below.")

    print("\n" + "=" * 78)
    print("[C] CAN EACH RULE EVER BE UNIQUELY MATCHED?")
    print("=" * 78)
    fired: Counter[int] = Counter()
    alone: Counter[int] = Counter()
    for _, _, m in matched:
        for mid in m.misconceptions:
            fired[mid] += 1
            if m.is_unique:
                alone[mid] += 1
    print(f"  {'mid':>5}  {'fired':>6}  {'alone':>6}  {'ever unique?':>13}  misconception")
    print("  " + "-" * 74)
    never = []
    for mid, n in fired.most_common():
        a = alone[mid]
        verdict = "yes" if a else "NEVER"
        if not a:
            never.append(mid)
        print(f"  {mid:>5}  {n:>6}  {a:>6}  {verdict:>13}  {names[mid][:38]}")

    print("\n  Rules that can NEVER reach |set| = 1 on this corpus:")
    for mid in never:
        r = rule_for(mid)
        print(f"    [{mid}] {names[mid][:62]}")
        if r and r.note:
            print(f"           note: {r.note}")
    print("\n  ARCHITECTURAL FINDING: a misconception whose rule is subsumed by, or")
    print("  co-extensive with, another's can never license reuse - it always needs a")
    print("  probe. The reuse-eligible fraction of a knowledge base is therefore bounded")
    print("  by the LOGICAL INDEPENDENCE of its rules, not by how many rules it has.")
    print("  Adding rules can *lower* the unique-match rate by creating new collisions.")

    # --- marginal effect of KB size on ambiguity ---
    print("\n" + "=" * 78)
    print("[D] ADDING RULES CAN REDUCE REUSE ELIGIBILITY")
    print("=" * 78)
    print("  Recomputing the unique-match rate with the two collision-prone rules")
    print("  (1402 subsumed by 1379; 1248 co-extensive with 2392) removed:")
    import components.rule_engine.rules as rules_mod

    original = rules_mod.RULES
    try:
        rules_mod.RULES = tuple(r for r in original if r.misconception_id not in (1402, 1248))
        trimmed = collect(items)
        tcard = Counter(m.cardinality for _, _, m in trimmed)
        tn = len(trimmed)
        print(f"    full KB    ({len(original)} rules): unique={unique/total:.1%}"
              f"  ambiguous={ambiguous/total:.1%}  unsupported={unsupported/total:.1%}")
        t_amb = tn - tcard[1] - tcard[0]
        print(f"    trimmed KB ({len(rules_mod.RULES)} rules): unique={tcard[1]/tn:.1%}"
              f"  ambiguous={t_amb/tn:.1%}  unsupported={tcard[0]/tn:.1%}")
        delta = tcard[1] / tn - unique / total
        print(f"\n    removing 2 rules changes the reuse ceiling by {delta:+.1%}")
        print("    => KB curation is an efficiency lever, not just a coverage question.")
    finally:
        rules_mod.RULES = original

    # --- plot ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.6))
    labels = ["unsupported\n|set|=0", "unique\n|set|=1", "ambiguous\n|set|>1"]
    vals = [unsupported, unique, ambiguous]
    colors = ["#9ca3af", "#16a34a", "#dc2626"]
    bars = ax1.bar(labels, vals, color=colors)
    for b, v in zip(bars, vals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 1, f"{v}\n{v/total:.0%}",
                 ha="center", fontsize=9)
    ax1.set_ylabel("episodes")
    ax1.set_title("T2 routing: only unique matches may reuse")
    ax1.set_ylim(0, max(vals) * 1.25)

    ks = sorted(card)
    ax2.bar([str(k) for k in ks], [card[k] for k in ks], color="#2563eb")
    ax2.set_xlabel("|set| (misconceptions explaining the answer)")
    ax2.set_ylabel("episodes")
    ax2.set_title("Set-cardinality distribution")
    fig.suptitle("POC-4: ambiguity is a signal, not a cache failure", fontsize=12)
    fig.tight_layout()
    out = HERE / "ambiguity.png"
    fig.savefig(out, dpi=130)
    print(f"\nsaved plot -> {out}")


if __name__ == "__main__":
    main()
