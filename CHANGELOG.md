# Changelog

## 0.3.0 — December 2026 (not yet released)

Built on the public tests of FLARE 0.2 in [agent-boundary-experiments](https://github.com/TheNovacene/agent-boundary-experiments). Every rule change below was decided by Kirstin Stevens on 9 December 2026. Code, tests and evaluation by Claude (Anthropic).

### SSNZ: rewriting by meaning, not by swap

- **Ownership-aware rewriting** (`flare/ssnz.py`). "our" for a thing is the person's: "your" when the model speaks to the person, "<name>'s" when an agent speaks to others on the person's behalf (`principal_name`), "the" with no name. 0.2 wrote "my", which moved ownership to the model. Kirstin Stevens identified this limit on 8 December 2026, from an offline replay, before experiment 2 ran; experiment 2 then tested the fix.
- **Shared spaces**: "our conversation" → "this conversation".
- **The speaker's side**: "on our end", "on our side", "on our part" become "on my end" and so on.
- **Joint action** becomes singular with the verb mended: "we're" → "I'm", "we are" → "I am". Fixes 0.2's "I're".
- **"let's"** is left as written, and counted (`LETS_OBSERVED`): an invitation, not a claim of shared identity.
- **Optional model step** (`flare/rewriter.py`), off by default. Solidarity sentences that no swap can mend ("We've got this together") can be sent to Gemini with a fixed instruction. The answer must pass FLARE's checks (no plurals, no joint self or constant presence, no added "let's", no identity fusion, no added number or name, one line, at most three sentences, not much longer). If it fails, or the model is unreachable, the sentence is replaced with a fixed, honest sentence (`solidarity_fallback_sentence`, "I can help with this." by default), and the fallback is evidenced. The joint-self check and the fixed sentence were added after the first live trial ([evaluation 0003](evaluations/0003_rewriter_first_live_trial.md)), in which Gemini wrote "I am always here" and "You and I make a great team". Only the flagged sentence is sent, the person's name is replaced with a placeholder first, and the API key is read from the environment only. Read the module's data-protection note before switching it on.
- **Solidarity sentences with the model step off** also get the fixed sentence, with the reason "model step off" evidenced. The rules alone gave "I'm in this together" and "I make a great team, you and I". Decided by Kirstin Stevens on 9 December 2026, after the second live trial.
- **`audience`** on `BoundaryEngine.apply`: `"human"` (default) or `"others"`.

### Loop prompt

- **Reworded**: "This topic has come up a few times. …" 0.2's began "We've gone around this topic", a plural FLARE forbids, added after SSNZ had run.
- **Silent when asked**: with `do_not_disturb`, or for a message not addressed to the person, the prompt is not added; the firing is evidenced as `flare.recursion.withheld`. In experiment 2, 0.2 added it 30 times to messages for people who had asked not to be disturbed.

### Configuration

- **Settings file**: `BoundaryConfig.from_file()` reads JSON ([`flare.example.json`](flare.example.json)). Unknown settings are refused; anything that looks like a secret is refused.

### Evidence stream

- New events: `flare.ssnz.model_rewrite`, `flare.ssnz.fallback`, `flare.ssnz.lets_observed`, `flare.recursion.withheld` ([EVIDENCE.md](EVIDENCE.md)). As before, counts and outcomes only, never text.

### Documentation, tests and evaluation

- README: "What FLARE does" now describes what the code does. The 0.2 text promised rewrites and fusion phrases the code did not perform.
- `tests/test_flare.py`: 29 tests, no network.
- [`evaluations/0002_flare_0_3_replay.md`](evaluations/0002_flare_0_3_replay.md): 1,151 real agent messages replayed through 0.2 and 0.3. Ownership displaced in 504 cases with 0.2, in none with 0.3.
- `harness/try_rewriter.py`: tries the model step on invented sentences. Its first run is [evaluation 0003](evaluations/0003_rewriter_first_live_trial.md).

### Kept for reproducibility

- `rules.rewrite_we_to_i`, the 0.2 swap, is kept so that published experiments can be repeated. FLARE 0.3 no longer uses it.
