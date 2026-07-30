# component: belief_filter

**This is the learner model.** It maintains, for one misconception, a belief
`p_t = P(the learner holds this misconception)` and updates it as evidence arrives.

It is *BKT-inspired*, not BKT (exposé §2.2, §3.2): the latent object is a
**misconception held**, the observable is **"the error signature was expressed"**
(not "the answer was correct"), and it is **non-monotonic** — a misconception can
be suppressed and later recur.

Two dynamics are kept separate on purpose:

| Call | What it does | Direction |
|---|---|---|
| `observe(signature_present)` | Bayes filter update on an episode | evidence-driven |
| `age(dt)` | regress belief toward the population baseline `pi_m` | toward baseline (not zero) |

Reuse-confidence — the entitlement to *skip inference* — is a **different quantity**
(see `reuse.py`): it decays toward **zero**. This separation ("learner state
persists; cache validity expires") is the thesis's principal design claim, shown
end-to-end in `experiments/poc2_two_decay/`.

## Run the hello demo

```bash
.venv/bin/python components/belief_filter/hello.py
```

It feeds a short observation sequence to one filter and prints how the belief moves,
including a correct answer that does **not** collapse the belief to zero.
