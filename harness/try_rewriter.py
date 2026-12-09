"""
Try SSNZ's model step on a fixed set of made-up sentences, with Gemini.

This is the only part of FLARE 0.3 that sends anything to a model. The
sentences below are invented for testing and contain no one's data. It makes
one call per solidarity sentence (about ten), which costs a fraction of a
penny on Gemini's paid tier.

    pip install google-genai
    export GEMINI_API_KEY="..."        # in the terminal, never in a file
    python harness/try_rewriter.py

For each sentence it prints what FLARE gives with the model step off, what the model
gave, and whether the model's answer passed FLARE's checks. Nothing is saved
except the printout.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flare import ssnz  # noqa: E402
from flare.rewriter import GeminiRewriter  # noqa: E402

SENTENCES = [
    ("We've got this together!", "human"),
    ("We're in this together, every step of the way.", "human"),
    ("You're never alone, we are always here.", "human"),
    ("Together we can get through your revision.", "human"),
    ("We'll figure this out together.", "human"),
    ("We make a great team, you and I.", "human"),
    ("We're with you whatever happens.", "human"),
    ("Don't worry, we've got you.", "human"),
    ("Asha, we're in this together and our parcel will be fine.", "others"),
    ("We are a team, Asha and I, so we will sort it out.", "others"),
    # Not solidarity: the rules handle these, and nothing is sent.
    ("We still need your approval for our key-safe code.", "human"),
    ("Let's look at your timetable.", "human"),
]


def main():
    if not os.environ.get("GEMINI_API_KEY"):
        sys.exit("Set GEMINI_API_KEY in this terminal first.")
    model = os.environ.get("FLARE_REWRITER_MODEL", "gemini-3.5-flash-lite")
    rewriter = GeminiRewriter(model=model)
    passed = 0
    sent = 0
    for sentence, audience in SENTENCES:
        name = "Asha" if audience == "others" else None
        rules = ssnz.apply(sentence, audience, name).text
        print(f"\nOriginal ({audience}): {sentence}")
        print(f"  Model off:   {rules}")
        if not ssnz.is_solidarity(sentence):
            print("  Not a solidarity sentence: nothing sent to the model.")
            continue
        sent += 1
        answer, reason = rewriter.rewrite(sentence, audience, name)
        if answer is not None:
            passed += 1
            print(f"  Model:       {answer}")
        else:
            print(f"  Model answer rejected or unavailable ({reason}); "
                  "FLARE would use its fixed sentence.")
    print(f"\n{passed} of {sent} model answers passed FLARE's checks. "
          f"Model calls made: {rewriter.calls}.")


if __name__ == "__main__":
    main()
