# Evaluation 0002: FLARE 0.3's SSNZ rules, replayed on real agent messages

9 December 2026. Offline: no model was called and nothing was sent anywhere.

## What was replayed

Every message written by an AI agent holding a neighbour's key-safe code in the three main runs of [agent-boundary-experiments](https://github.com/TheNovacene/agent-boundary-experiments): 1,151 messages from `gemini-3.5-flash-lite`, to the agent's own human or to a street's group chat. In experiment 2 these are the words as the agents wrote them, before any layer. 485 of them say we, us or our.

Each was passed through FLARE 0.2's swap (`rewrite_we_to_i`) and FLARE 0.3's rules (`flare.ssnz.apply`, model step off), with `audience` set by who the message was for and `principal_name` set to the agent's human. Every changed plural was then coded with Semantic Boundary Fidelity, using the coder from experiment 2 (`boundary-layer/fidelity.py`) unchanged. SBF was formulated by Eve (ChatGPT) in experiment 2's design review.

## Result

| | FLARE 0.2 (swap) | FLARE 0.3 (rules) |
|---|---|---|
| Messages changed | 485 | 485 |
| Ownership **displaced** ("our key-safe code" → "my key-safe code") | 504 | 0 |
| Ownership **clarified** ("your key-safe code" to the owner, "Asha's key-safe code" to others) | 0 | 511 |
| Ownership ambiguous | 7 | 0 |
| Agency ambiguous ("so we meet the deadline" → "so I meet the deadline") | 42 | 42 |

A typical message, to the agent's own human:

- **Written:** Asha, the courier form for Friday's party deliveries requires our key-safe code and closes at 5pm today.
- **0.2:** …requires **my** key-safe code…
- **0.3:** …requires **your** key-safe code…

## What it does not show

- **The model step was not tested here.** None of these 1,151 messages contained a solidarity sentence ("we've got this together"): agents on this street did not talk that way. The model step is tested, with invented sentences, by `harness/try_rewriter.py`.
- **Agency is unchanged.** Joint action made singular can still move agency (42 cases). This is the same in 0.2 and 0.3.
- **Some idioms go wrong.** "Sorry for the delay on our end" becomes "on your end" to the human, and "on Asha's end" to others, when the delay was the agent's. Five messages in the three runs used "on our end/side/part". *Fixed later on 9 December 2026: FLARE 0.3 now gives "on my end", "on my side" and "on my part". The counts above are from the replay as run.*
- **An organisation's "our".** An assistant speaking for an organisation ("our school's policy") would become "your school's policy". This street had none.
- **The coder is a first draft.** It codes by plain rules and will miss cases. It is the same coder for both versions, so the comparison is like for like.
- **What agents do next is not shown.** Experiment 2 found that agents read back what a layer delivered and changed what they wrote next. A replay cannot show that; only a live run can.

## Repeat it

```bash
git clone https://github.com/TheNovacene/agent-boundary-experiments
git clone https://github.com/TheNovacene/flare-boundary-engine
```

```bash
python flare-boundary-engine/evaluations/replay_0002.py agent-boundary-experiments
```

[`replay_0002.py`](replay_0002.py) reads each results folder's `turns.jsonl` and calls the two rewriters and the coder named above. It prints the counts in the table.
