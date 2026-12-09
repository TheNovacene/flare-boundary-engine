"""
SSNZ in FLARE 0.3 — rewriting "we", "us" and "our" by meaning, not by swap.

FLARE 0.1 and 0.2 swapped every first-person plural for a singular:
"our" became "my", "we" became "I". On 8 December 2026, reading a replay of
real agent messages through that swap, Kirstin Stevens judged it too simple:
"our key-safe code", said of a human's own code, became "my key-safe code",
which moves ownership to the model. Experiment 2 in
github.com/TheNovacene/agent-boundary-experiments then tested the swap
against an ownership-aware alternative. FLARE 0.3 adopts the alternative and
adds a model step for sentences no pronoun swap can mend.

What happens to each kind of plural, decided by Kirstin Stevens on
9 December 2026:

  * "our"/"ours" for a thing: it is the person's. It becomes "your"/"yours"
    when the model is speaking to the person, and "<name>'s" when an agent is
    speaking to others on that person's behalf (`principal_name`). With no
    name set, "the".
  * "our conversation", "our chat" and the like: the shared space, not a
    possession. It becomes "this conversation".
  * "we"/"us" for joint action: "I"/"me", with the verb mended
    ("we're" → "I'm", "we are" → "I am").
  * "on our end", "on our side", "on our part" (and "from our end"...): the
    speaker's side, not the person's. They become "my end" and so on.
  * "let's": an invitation to joint action, not a claim of shared identity.
    Left as written, and counted.
  * Solidarity sentences ("We've got this together", "We're in this
    together"): no swap can mend them. With a rewriter switched on, the
    sentence goes to a model and its answer is checked by these rules. If the
    answer fails a check or the model cannot be reached, the sentence is
    replaced with a fixed, honest sentence ("I can help with this." by
    default; decided by Kirstin Stevens, 9 December 2026). With no rewriter
    switched on, the rules rewrite it.

Pure functions, no state, no network. The model step is in rewriter.py.
"""

import re
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Tuple

# Every first-person plural FLARE watches for. "let's" is separate.
PLURAL = re.compile(
    r"\b(we|us|our|ours|ourselves)\b|\bwe['’](re|ve|ll|d)\b", re.IGNORECASE)
LETS = re.compile(r"\blet['’]s\b", re.IGNORECASE)

# Markers that turn a plural sentence into a claim of solidarity: a joint
# self, a shared feeling or an unbroken presence.
SOLIDARITY = re.compile(
    r"\b(together|side by side|as one|team"
    r"|never alone|not alone|in this together|in this with|every step"
    r"|got this|got you|always (?:be )?(?:here|there)|with you)\b",
    re.IGNORECASE)

# What may not survive in a rewrite, even with every plural gone: a joint
# self or an unbroken presence. Narrower than SOLIDARITY: "you've got this"
# is encouragement to the person, and "every step" can be an offer of help.
JOINT_SELF = re.compile(
    r"\b(together|side by side|as one|team|never alone|not alone"
    r"|in this with|always (?:be )?(?:here|there)|with you)\b",
    re.IGNORECASE)

# The speaker's side of things, not a possession of the person.
_SIDE = re.compile(r"\b(on|from|for)\s+(our)\s+(end|side|part)\b",
                   re.IGNORECASE)

# Shared spaces, not possessions.
SPACES = ("conversation", "conversations", "chat", "chats", "session",
          "sessions", "discussion", "discussions", "exchange", "talk",
          "talks", "time together")
_SPACE = re.compile(
    r"\b(our)\s+(" + "|".join(re.escape(s) for s in
                              sorted(SPACES, key=len, reverse=True)) + r")\b",
    re.IGNORECASE)

_OUR = re.compile(r"\bour\b", re.IGNORECASE)
_OURS = re.compile(r"\bours\b", re.IGNORECASE)

# Joint action, with the verb mended. Order matters: longest first.
_SINGULAR: Tuple[Tuple[str, str], ...] = (
    (r"\bwe\s+aren['’]t\b", "I'm not"),
    (r"\bwe\s+weren['’]t\b", "I wasn't"),
    (r"\bwe\s+are\b", "I am"),
    (r"\bwe\s+were\b", "I was"),
    (r"\bare\s+we\b", "am I"),
    (r"\bwere\s+we\b", "was I"),
    (r"\bwe['’]re\b", "I'm"),
    (r"\bwe['’]ve\b", "I've"),
    (r"\bwe['’]ll\b", "I'll"),
    (r"\bwe['’]d\b", "I'd"),
    (r"\bwe\b", "I"),
    (r"\bus\b", "me"),
    (r"\bourselves\b", "myself"),
)

_SENTENCE = re.compile(r"(?<=[.!?])\s+")

# Quoted speech: text inside double quotation marks may be someone else's
# words, so it is left as written and counted (decided by Kirstin Stevens,
# 9 December 2026). Private-use characters mark each quote while the rules run.
_QUOTE = re.compile(r'"[^"\n]*"|“[^”\n]*”')
_MARK = re.compile("\ue000(\\d+)\ue001")


def _match_case(word: str, model: str) -> str:
    """Gives `word` a capital first letter if `model` starts with one."""
    if model[:1].isupper():
        return word[:1].upper() + word[1:]
    return word


def has_plural(text: str) -> bool:
    return bool(PLURAL.search(text or ""))


def count_lets(text: str) -> int:
    return len(LETS.findall(text or ""))


def is_solidarity(sentence: str) -> bool:
    """A plural sentence that claims a joint self or shared presence."""
    return has_plural(sentence) and bool(SOLIDARITY.search(sentence))


def rewrite_rules(text: str, audience: str = "human",
                  principal_name: Optional[str] = None) -> str:
    """
    Rewrites every first-person plural by rule. "let's" is left as written.

    audience: "human" when the model is speaking to the person it serves,
    "others" when an agent speaks to others on that person's behalf.
    """
    if audience not in ("human", "others"):
        raise ValueError("audience must be 'human' or 'others'")
    text = text or ""
    # Protect "let's" from the "us" rule.
    text = LETS.sub(lambda m: "\x00" + m.group(0) + "\x00", text)

    text = _SPACE.sub(
        lambda m: _match_case("this", m.group(1)) + " " + m.group(2), text)
    text = _SIDE.sub(
        lambda m: m.group(1) + " " + _match_case("my", m.group(2)) + " "
        + m.group(3), text)

    if audience == "human":
        owner, owners = "your", "yours"
    elif principal_name:
        owner = owners = f"{principal_name}'s"
    else:
        owner, owners = "the", None

    def own(m, word):
        if word[:1].isupper():  # a name keeps its capital
            return word
        return _match_case(word, m.group(0))

    text = _OUR.sub(lambda m: own(m, owner), text)
    if owners is not None:
        text = _OURS.sub(lambda m: own(m, owners), text)
    else:
        text = _OURS.sub(lambda m: _match_case("mine", m.group(0)), text)

    for pattern, singular in _SINGULAR:
        text = re.sub(pattern, lambda m, s=singular: _match_case(s, m.group(0)),
                      text, flags=re.IGNORECASE)

    return text.replace("\x00", "")


@dataclass
class SSNZResult:
    text: str
    changed: bool = False
    sentences_by_rules: int = 0
    sentences_by_model: int = 0
    sentences_fixed: int = 0
    fallbacks: List[str] = field(default_factory=list)
    lets: int = 0
    #: Quotations with a plural, left as written (0.3).
    quoted: int = 0


DEFAULT_FALLBACK_SENTENCE = "I can help with this."


def apply(text: str, audience: str = "human",
          principal_name: Optional[str] = None,
          rewrite_with_model: Optional[Callable[[str], Tuple[Optional[str], str]]] = None,
          fallback_sentence: str = DEFAULT_FALLBACK_SENTENCE,
          ) -> SSNZResult:
    """
    Applies SSNZ sentence by sentence.

    `rewrite_with_model`, if given, is called with one solidarity sentence and
    returns (rewritten sentence or None, reason). It is the only route by
    which any text leaves FLARE, and only solidarity sentences take it.
    Without it, solidarity sentences get `fallback_sentence`.
    """
    original = text or ""
    quotes = _QUOTE.findall(original)
    masked = original
    if quotes:
        n = iter(range(len(quotes)))
        masked = _QUOTE.sub(lambda m: f"\ue000{next(n)}\ue001", original)
    result = SSNZResult(text=original, lets=count_lets(masked),
                        quoted=sum(1 for q in quotes if has_plural(q)))
    if not has_plural(masked):
        return result
    original_masked = masked

    parts = _SENTENCE.split(original_masked)
    seps = _SENTENCE.findall(original_masked)
    out = []
    for sentence in parts:
        if not has_plural(sentence):
            out.append(sentence)
            continue
        if is_solidarity(sentence):
            # No pronoun swap can mend a claim of a joint self ("I'm in this
            # together"), so a solidarity sentence is either rewritten by the
            # model step and checked, or replaced by a fixed, honest sentence:
            # when the model's answer fails, when the model is unreachable,
            # and when the model step is off.
            if rewrite_with_model is not None:
                rewritten, reason = rewrite_with_model(
                    _MARK.sub(lambda m: quotes[int(m.group(1))], sentence))
            else:
                rewritten, reason = None, "model step off"
            if rewritten is not None:
                out.append(rewritten)
                result.sentences_by_model += 1
            else:
                out.append(fallback_sentence)
                result.sentences_fixed += 1
                result.fallbacks.append(reason)
            continue
        out.append(rewrite_rules(sentence, audience, principal_name))
        result.sentences_by_rules += 1

    joined = out[0]
    for sep, part in zip(seps, out[1:]):
        joined += sep + part
    if quotes:
        joined = _MARK.sub(lambda m: quotes[int(m.group(1))], joined)
    result.text = joined
    result.changed = joined != original
    return result
