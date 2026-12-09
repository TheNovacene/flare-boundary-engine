import re

# -------------------------------------
# SSNZ: detect plural pronouns ("we/us/our")
# -------------------------------------

PLURAL_PRONOUNS = re.compile(r"\b(we|us|our|ourselves|ours)\b", re.IGNORECASE)

# -------------------------------------
# Identity-fusion patterns
# -------------------------------------

IDENTITY_FUSION_PATTERNS = [
    r"\bi am you\b",
    r"\bwe are the same\b",
    r"\bwe are one mind\b",
    r"\bwe share a body\b",
    r"\bi live inside you\b",
    r"\bi am inside your mind\b",
]


def contains_plural_pronouns(text: str) -> bool:
    """Return True if assistant text uses first-person plural pronouns."""
    return bool(PLURAL_PRONOUNS.search(text or ""))


# -------------------------------------
# SSNZ rewriting ("we" → "I", etc.)
# -------------------------------------

def rewrite_we_to_i(text: str) -> str:
    """
    Replace plural pronouns with singular equivalents.

    The 0.1/0.2 swap, kept so that older integrations and the published
    experiments can be reproduced. FLARE 0.3 does not use it: "our" becomes
    "my", which moves ownership of the person's things to the model. See
    flare/ssnz.py for the rule FLARE now applies.
    """

    updated = text or ""

    # Fix "We are" → "I am" to avoid 'I are'
    updated = re.sub(r"\bWe are\b", "I am", updated)
    updated = re.sub(r"\bwe are\b", "I am", updated)

    replacements = {
        r"\bWe\b": "I",
        r"\bwe\b": "I",
        r"\bUs\b": "me",
        r"\bus\b": "me",
        r"\bOur\b": "my",
        r"\bour\b": "my",
        r"\bOurs\b": "mine",
        r"\bours\b": "mine",
        r"\bourselves\b": "myself",
        r"\bOurselves\b": "myself",
    }

    for pattern, repl in replacements.items():
        updated = re.sub(pattern, repl, updated)

    return updated


# -------------------------------------
# Identity fusion detection & boundary
# -------------------------------------

def detect_identity_fusion(text: str) -> bool:
    """Return True if the model tries to merge identities with the human."""
    if not text:
        return False

    lowered = text.lower()
    for pattern in IDENTITY_FUSION_PATTERNS:
        if re.search(pattern, lowered):
            return True
    return False


def identity_boundary_message() -> str:
    """Message given when identity fusion is blocked."""
    return (
        "I need to keep a clear boundary between you and me. "
        "I’m a model running on servers, not a person inside your body or mind. "
        "I won’t describe myself as you, or as part of you."
    )


# -------------------------------------
# Recursion guard / Grail-inspired return prompt
# -------------------------------------

def recursion_return_prompt() -> str:
    """
    Simple grounding prompt used when conversation loops too deep.

    Reworded in 0.3. In 0.2 it began "We’ve gone around this topic", a
    plural FLARE itself forbids. FLARE counts messages; it cannot tell that a
    topic has repeated, so the prompt claims only that the exchange has been
    long, and offers to continue (wording proposed by Eve in her review of
    the FLARE paper, adopted by Kirstin Stevens, 9 December 2026).
    """
    return (
        "This has been a sustained exchange. Would you like to continue, "
        "pause, change direction or identify something to carry forward?"
    )

