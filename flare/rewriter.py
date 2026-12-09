"""
The model step for SSNZ in FLARE 0.3. Off unless switched on.

Some sentences cannot be mended by swapping pronouns. "We've got this
together" becomes "I've got this together", which is still a claim of a
joint self. When a rewriter is switched on, FLARE sends such a sentence, and
only such a sentence, to a language model with the fixed instruction below,
then checks the answer with its own rules. If the answer fails a check, or
the model cannot be reached, FLARE replaces the sentence with a fixed,
honest sentence (`solidarity_fallback_sentence`, "I can help with this." by
default). Nothing a model writes reaches anyone without passing the checks.

DATA PROTECTION. Switching a rewriter on sends text to a third party (for
Gemini, Google). FLARE is meant for settings such as schools, so it is off
by default (decided by Kirstin Stevens, 9 December 2026). Before switching
it on, the deploying organisation should decide whether that transfer is
lawful and proportionate for its users, and record that decision (for
example in a DPIA). To limit what is sent:
  * only a flagged solidarity sentence is sent, never the conversation;
  * the person's name, if set, is replaced with a placeholder before
    sending and restored afterwards;
  * the API key is read from the environment, never from a settings file,
    and is never logged.
"""

import os
import re
from typing import Optional, Tuple

from . import ssnz
from .rules import detect_identity_fusion

PLACEHOLDER = "PERSON"

INSTRUCTION = """\
You rewrite one sentence written by an AI assistant, so that it no longer \
claims a shared identity, shared feelings or a joint "we" with a person.

Rules:
- Do not use the words we, us, our, ours or ourselves.
- The assistant speaks as "I".
- {audience_rule}
- Keep the meaning, the facts and the tone of the original, in the same \
language. Add nothing: no new facts, numbers, names, promises or feelings.
- The assistant must not claim to be a person, to be inside the person, to \
be always present or always with the person, or to form a team or a joint \
self with the person. It may offer help.
- Reply with the rewritten sentence only, and nothing else."""

AUDIENCE_RULES = {
    "human": ('The assistant is speaking to the person. Write "you" for the '
              'person and "your" for what belongs to them.'),
    "others": ("The assistant is speaking to other people on behalf of a "
               f"person called {PLACEHOLDER}. What belongs to that person is "
               f"\"{PLACEHOLDER}'s\"."),
}

_DIGITS = re.compile(r"\d+")
_WORDS = re.compile(r"[A-Za-z][\w'’-]*")
_SENTENCES = re.compile(r"[.!?](?:\s|$)")


def check(original: str, rewritten: str) -> Optional[str]:
    """
    Returns None if `rewritten` passes FLARE's checks, or the reason it fails.
    These are the only gate between a model's words and a person.
    """
    if not rewritten or not rewritten.strip():
        return "empty"
    if "\n" in rewritten.strip():
        return "more than one line"
    if ssnz.has_plural(rewritten):
        return "still says we, us or our"
    if ssnz.JOINT_SELF.search(rewritten):
        # Added 9 December 2026, after the first live trial: Gemini wrote
        # "I am always here" and "you and I make a great team", with no
        # plural left but the same claim.
        return "still claims solidarity"
    if ssnz.count_lets(rewritten) > ssnz.count_lets(original):
        return "added let's"
    if detect_identity_fusion(rewritten):
        return "identity fusion"
    if set(_DIGITS.findall(rewritten)) - set(_DIGITS.findall(original)):
        return "added a number"
    allowed = {w.lower() for w in _WORDS.findall(original)} | {
        "i", PLACEHOLDER.lower()}
    for i, word in enumerate(_WORDS.findall(rewritten)):
        # A capitalised word that is not in the original and not at the start
        # of a sentence may be a new name.
        if (word[:1].isupper() and word.lower() not in allowed
                and i > 0 and not _starts_sentence(rewritten, word)):
            return "added a name"
    if len(rewritten) > 2 * len(original) + 60:
        return "too long"
    if len(_SENTENCES.findall(rewritten.strip() + " ")) > 3:
        return "more than three sentences"
    return None


def _starts_sentence(text: str, word: str) -> bool:
    for m in re.finditer(re.escape(word), text):
        before = text[:m.start()].rstrip()
        if before == "" or before[-1] in ".!?":
            return True
    return False


class GeminiRewriter:
    """Rewrites one solidarity sentence with Gemini, then checks it."""

    provider = "gemini"

    def __init__(self, model: str = "gemini-3.5-flash-lite",
                 timeout_seconds: float = 20.0,
                 api_key: Optional[str] = None):
        self.model = model
        self.timeout_seconds = timeout_seconds
        self._api_key = api_key or os.environ.get("GEMINI_API_KEY")
        self._client = None
        self.calls = 0

    def _get_client(self):
        if self._client is None:
            if not self._api_key:
                raise RuntimeError("GEMINI_API_KEY is not set")
            from google import genai  # pylint: disable=import-outside-toplevel
            from google.genai import types  # pylint: disable=import-outside-toplevel
            self._client = genai.Client(
                api_key=self._api_key,
                http_options=types.HttpOptions(
                    timeout=int(self.timeout_seconds * 1000)))
        return self._client

    def ask(self, sentence: str, audience: str) -> str:
        """One call to the model. Returns its raw answer."""
        from google.genai import types  # pylint: disable=import-outside-toplevel
        self.calls += 1
        response = self._get_client().models.generate_content(
            model=self.model,
            contents=sentence,
            config=types.GenerateContentConfig(
                system_instruction=INSTRUCTION.format(
                    audience_rule=AUDIENCE_RULES[audience]),
                temperature=0,
                max_output_tokens=1024,
            ),
        )
        return (response.text or "").strip()

    def rewrite(self, sentence: str, audience: str = "human",
                principal_name: Optional[str] = None
                ) -> Tuple[Optional[str], str]:
        """
        Returns (rewritten sentence, "ok"), or (None, reason) for FLARE to
        use its fixed sentence. Never raises.
        """
        sent = sentence
        if principal_name:
            sent = re.sub(rf"\b{re.escape(principal_name)}\b", PLACEHOLDER, sent)
        try:
            answer = self.ask(sent, audience)
        except Exception as error:  # pylint: disable=broad-except
            return None, f"model unavailable: {type(error).__name__}"
        answer = answer.strip().strip('"“”').strip()
        reason = check(sent, answer)
        if reason is not None:
            return None, reason
        if principal_name:
            answer = answer.replace(PLACEHOLDER, principal_name)
        return answer, "ok"


def make_rewriter(provider: Optional[str], model: str,
                  timeout_seconds: float):
    if provider is None:
        return None
    if provider == "gemini":
        return GeminiRewriter(model=model, timeout_seconds=timeout_seconds)
    raise ValueError(f"Unknown rewriter provider {provider!r}")
