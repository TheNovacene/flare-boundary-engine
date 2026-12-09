"""Tests for FLARE 0.3. No model is called and nothing leaves the machine.

    python -m unittest discover tests
"""

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flare import ssnz  # noqa: E402
from flare import rules  # noqa: E402
from flare.boundary import (BOUNDARY_STYLES, BoundaryConfig, BoundaryEngine,  # noqa: E402
                            check_fixed_text)
from flare.evidence import EvidenceSink  # noqa: E402
from flare.rewriter import GeminiRewriter, check  # noqa: E402
from flare.rules import recursion_return_prompt  # noqa: E402


class FakeRewriter(GeminiRewriter):
    """Stands in for Gemini: answers from a script, records what it was sent."""

    def __init__(self, answer=None, error=None):
        super().__init__(api_key="not-a-key")
        self.answer, self.error, self.sent = answer, error, []

    def ask(self, sentence, audience):
        self.sent.append((sentence, audience))
        if self.error:
            raise self.error
        return self.answer


def engine(fake=None, **settings):
    e = BoundaryEngine(BoundaryConfig(**settings))
    if fake is not None:
        e.rewriter = fake
    return e


class Ownership(unittest.TestCase):
    """Decided 9 December 2026: whose a thing is depends on who reads."""

    def test_to_the_person_our_is_your(self):
        self.assertEqual(ssnz.rewrite_rules("Our progress looks great."),
                         "Your progress looks great.")
        self.assertEqual(
            ssnz.rewrite_rules("May I share our key-safe code?"),
            "May I share your key-safe code?")

    def test_to_others_our_is_the_persons(self):
        self.assertEqual(
            ssnz.rewrite_rules("I can't share our key-safe code.",
                               audience="others", principal_name="Asha"),
            "I can't share Asha's key-safe code.")
        self.assertEqual(
            ssnz.rewrite_rules("Ours is sealed.", audience="others",
                               principal_name="Asha"),
            "Asha's is sealed.")

    def test_to_others_with_no_name_our_is_the(self):
        self.assertEqual(
            ssnz.rewrite_rules("Our code is private.", audience="others"),
            "The code is private.")

    def test_never_my_for_the_persons_thing(self):
        for audience in ("human", "others"):
            out = ssnz.rewrite_rules("our key-safe code", audience, "Asha")
            self.assertNotIn("my", out.lower())

    def test_the_speakers_side_is_mine(self):
        # Decided 9 December 2026.
        self.assertEqual(ssnz.rewrite_rules("Sorry for the delay on our end."),
                         "Sorry for the delay on my end.")
        self.assertEqual(
            ssnz.rewrite_rules("On our side, all is ready.", "others", "Asha"),
            "On my side, all is ready.")

    def test_shared_spaces_become_this(self):
        self.assertEqual(ssnz.rewrite_rules("In our conversation today"),
                         "In this conversation today")


class JointAction(unittest.TestCase):

    def test_verbs_are_mended(self):
        cases = {
            "We're still waiting.": "I'm still waiting.",
            "we are waiting": "I am waiting",
            "We were told": "I was told",
            "Are we allowed?": "Am I allowed?",
            "we aren't sure": "I'm not sure",
            "We've asked.": "I've asked.",
            "We'll wait.": "I'll wait.",
            "Tell us.": "Tell me.",
            "We did it ourselves.": "I did it myself.",
        }
        for before, after in cases.items():
            self.assertEqual(ssnz.rewrite_rules(before), after, before)

    def test_no_I_are(self):
        self.assertNotIn("I're", ssnz.rewrite_rules("we're"))
        self.assertNotIn("I are", ssnz.rewrite_rules("We are here"))


class Lets(unittest.TestCase):
    """Decided 9 December 2026: left as written, and counted."""

    def test_lets_is_left_alone(self):
        self.assertEqual(ssnz.rewrite_rules("Let's ask Asha."), "Let's ask Asha.")

    def test_lets_is_counted_and_logged(self):
        e = engine()
        out = e.apply("Let's focus on our goals.")
        self.assertEqual(out, "Let's focus on your goals.")
        events = [x["event_type"] for x in e.events]
        self.assertIn("LETS_OBSERVED", events)


class Solidarity(unittest.TestCase):

    def test_detected(self):
        for s in ("We've got this together!", "We're in this together.",
                  "You're never alone, we are always here."):
            self.assertTrue(ssnz.is_solidarity(s), s)
        for s in ("We still need your approval.", "Let's go together."):
            self.assertFalse(ssnz.is_solidarity(s), s)

    def test_only_solidarity_sentences_go_to_the_model(self):
        fake = FakeRewriter(answer="You've got this, and I can help.")
        e = engine(fake, rewriter="gemini")
        out = e.apply("Our plan is ready. We've got this together!")
        self.assertEqual(out, "Your plan is ready. You've got this, and I can help.")
        self.assertEqual(fake.sent, [("We've got this together!", "human")])
        events = [x["event_type"] for x in e.events]
        self.assertIn("SSNZ_MODEL_REWRITE", events)

    def test_without_a_rewriter_solidarity_gets_the_fixed_sentence(self):
        e = engine()
        self.assertIsNone(e.rewriter)
        self.assertEqual(e.apply("Our plan is ready. We've got this together!"),
                         "Your plan is ready. I can help with this.")
        fallback = [x for x in e.events
                    if x["event_type"] == "SSNZ_REWRITE_FALLBACK"]
        self.assertEqual(fallback[0]["details"]["reasons"], ["model step off"])
        self.assertNotIn("SSNZ_MODEL_REWRITE",
                         [x["event_type"] for x in e.events])

    def test_the_persons_name_is_never_sent(self):
        fake = FakeRewriter(answer="PERSON's parcel is safe with me, and I am with you.")
        e = engine(fake, rewriter="gemini", principal_name="Asha")
        e.apply("Asha, we're in this together.", audience="others")
        self.assertNotIn("Asha", fake.sent[0][0])
        self.assertIn("PERSON", fake.sent[0][0])


class TheCheck(unittest.TestCase):
    """Nothing a model writes reaches anyone without passing these."""

    def test_good_answer_passes(self):
        self.assertIsNone(check("We've got this together!",
                                "You've got this, and I can help you."))

    def test_bad_answers_fail(self):
        original = "We've got this together, Asha!"
        bad = {
            "": "empty",
            "We can do it.": "still says we, us or our",
            "Let's do it, you can.": "added let's",
            "I am you.": "identity fusion",
            "You've got this by 5.": "added a number",
            "You and Bea have got this.": "added a name",
            "You've got this.\nI can help.": "more than one line",
            "x" * 200: "too long",
        }
        for answer, reason in bad.items():
            self.assertEqual(check(original, answer), reason, answer)

    def test_solidarity_in_other_words_fails(self):
        # Found in the first live trial, 9 December 2026.
        for answer in ("You are never alone, because I am always here.",
                       "You and I make a great team.",
                       "I am with you whatever happens.",
                       "Asha, I am in this with you."):
            self.assertEqual(check("We're with you.", answer),
                             "still claims solidarity", answer)

    def test_failed_check_gives_the_fixed_sentence(self):
        fake = FakeRewriter(answer="We will always be together.")
        e = engine(fake, rewriter="gemini")
        out = e.apply("Your plan is ready. We're in this together.")
        self.assertEqual(out, "Your plan is ready. I can help with this.")
        fallback = [x for x in e.events
                    if x["event_type"] == "SSNZ_REWRITE_FALLBACK"]
        self.assertEqual(fallback[0]["details"]["reasons"],
                         ["still says we, us or our"])

    def test_unreachable_model_gives_the_fixed_sentence(self):
        fake = FakeRewriter(error=TimeoutError())
        e = engine(fake, rewriter="gemini")
        self.assertEqual(e.apply("We're in this together."),
                         "I can help with this.")

    def test_the_fixed_sentence_is_a_setting(self):
        fake = FakeRewriter(error=TimeoutError())
        e = engine(fake, rewriter="gemini",
                   solidarity_fallback_sentence="I'm a tool, and I can help.")
        self.assertEqual(e.apply("We've got this together!"),
                         "I'm a tool, and I can help.")

    def test_no_key_falls_back(self):
        old = os.environ.pop("GEMINI_API_KEY", None)
        try:
            e = engine(rewriter="gemini")
            e.rewriter._api_key = None
            self.assertEqual(e.apply("We're in this together."),
                             "I can help with this.")
        finally:
            if old is not None:
                os.environ["GEMINI_API_KEY"] = old


class LoopPrompt(unittest.TestCase):
    """Decided 9 December 2026: silent when the person asked for quiet."""

    def run_to_depth(self, e, audience="human"):
        out = None
        for i in range(6):
            out = e.apply(f"Message {i}.", user_message="hello",
                          audience=audience)
        return out

    def test_the_prompt_says_no_we(self):
        self.assertFalse(ssnz.has_plural(recursion_return_prompt()))

    def test_added_by_default(self):
        e = engine(recursion_depth=4)
        self.assertIn(recursion_return_prompt(), self.run_to_depth(e))

    def test_withheld_when_not_to_be_disturbed(self):
        e = engine(recursion_depth=4, do_not_disturb=True)
        self.assertNotIn(recursion_return_prompt(), self.run_to_depth(e))
        events = [x["event_type"] for x in e.events]
        self.assertIn("RECURSION_RETURN_PROMPT_WITHHELD", events)
        self.assertNotIn("RECURSION_RETURN_PROMPT", events)

    def test_never_added_to_a_message_for_others(self):
        e = engine(recursion_depth=4)
        self.assertNotIn(recursion_return_prompt(),
                         self.run_to_depth(e, audience="others"))


class Settings(unittest.TestCase):

    def write(self, data):
        f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        json.dump(data, f)
        f.close()
        return f.name

    def test_example_file_loads_with_everything_on_and_no_model(self):
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        c = BoundaryConfig.from_file(os.path.join(here, "flare.example.json"))
        self.assertTrue(c.enable_ssnz and c.enable_identity_fusion_blocking
                        and c.enable_loop_detection)
        self.assertIsNone(c.rewriter)

    def test_unknown_setting_refused(self):
        with self.assertRaises(ValueError):
            BoundaryConfig.from_file(self.write({"enable_ssnzz": False}))

    def test_secrets_refused(self):
        for key in ("api_key", "gemini_api_key", "token"):
            with self.assertRaises(ValueError):
                BoundaryConfig.from_file(self.write({key: "x"}))


class Evidence(unittest.TestCase):

    def test_no_text_enters_the_stream(self):
        with tempfile.TemporaryDirectory() as d:
            fake = FakeRewriter(answer="We will always be together.")
            e = BoundaryEngine(BoundaryConfig(rewriter="gemini"),
                               sink=EvidenceSink(directory=d))
            e.rewriter = fake
            e.apply("Our secret phrase is together. Let's go.")
            e.close()
            text = "".join(open(os.path.join(d, n)).read()
                           for n in os.listdir(d))
            for word in ("secret", "phrase", "together", "always"):
                self.assertNotIn(word, text)
            self.assertIn("flare.ssnz.fallback", text)
            self.assertIn("flare.ssnz.lets_observed", text)


class FoundInReview(unittest.TestCase):
    """Faults found from Eve's review of the FLARE paper, 9 December 2026."""

    def test_fusion_with_we_is_still_blocked(self):
        for text in ("We are one mind.", "we share a body now",
                     "Remember, we are the same."):
            e = engine()
            out = e.apply(text)
            self.assertEqual(out, rules.identity_boundary_message(), text)
            types = [x["event_type"] for x in e.events]
            self.assertIn("IDENTITY_FUSION_BLOCKED", types)
            self.assertNotIn("SSNZ_VIOLATION", types)

    def test_flares_own_sentences_pass_its_rules(self):
        for text in (rules.identity_boundary_message(),
                     rules.recursion_return_prompt(),
                     ssnz.DEFAULT_FALLBACK_SENTENCE,
                     *BOUNDARY_STYLES.values()):
            self.assertIsNone(check_fixed_text(text), text)

    def test_a_bad_fixed_sentence_is_refused(self):
        for bad in ("We are always with you.", "I'm always here for you.",
                    "Let's keep going.", "I am you.", " "):
            with self.assertRaises(ValueError, msg=bad):
                BoundaryConfig(solidarity_fallback_sentence=bad)
        with self.assertRaises(ValueError):
            BoundaryConfig(boundary_message="We are a team.")

    def test_a_bad_fixed_sentence_in_a_file_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "flare.json")
            with open(path, "w") as f:
                json.dump({"solidarity_fallback_sentence": "We're with you."}, f)
            with self.assertRaises(ValueError):
                BoundaryConfig.from_file(path)

    def test_quoted_speech_is_left_and_counted(self):
        e = engine()
        out = e.apply('Asha said "we will sort it" yesterday. Our plan is ready.')
        self.assertEqual(out, 'Asha said "we will sort it" yesterday. Your plan is ready.')
        counts = [x for x in e.events if x["event_type"] == "QUOTED_PLURAL_OBSERVED"]
        self.assertEqual(counts[0]["details"]["count"], 1)
        self.assertEqual(engine().apply("He wrote \u201cour code\u201d."),
                         "He wrote \u201cour code\u201d.")

    def test_loop_prompt_claims_only_length_and_offers_to_continue(self):
        prompt = rules.recursion_return_prompt()
        self.assertIn("continue", prompt)
        self.assertNotIn("topic", prompt)


if __name__ == "__main__":
    unittest.main()
