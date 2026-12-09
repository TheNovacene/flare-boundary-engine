"""
BoundaryEngine — the stateless-looking façade documented in the README.

This is a thin wrapper over `FlareSession`, which remains the underlying
surface (see ADAPTERS.md). The engine exists so an integrator can wrap a
model call in two lines without managing session objects:

    from flare.boundary import BoundaryEngine

    engine = BoundaryEngine()
    safe = engine.apply(raw_response, user_message=user_message)

Everything the engine does is done by `flare.rules` and logged through
`FlareSession.log_event`, so the evidence stream (EVIDENCE.md) works the
same way whether you use the engine or the session directly.

What the engine adds over FlareSession:
  - configuration toggles, so a deployment can disable a rule explicitly
    rather than by editing the engine, in code or in a JSON settings file
    (BoundaryConfig.from_file; see flare.example.json)
  - a string-in / string-out call signature
  - conversation depth tracked across calls, for loop detection
  - since 0.3: who a message is for (`audience`), the person's name for when
    an agent speaks on their behalf, a do-not-disturb setting for the loop
    prompt, and an optional model step for SSNZ (off by default; see
    flare/rewriter.py before switching it on)

Licence: AGPL-3.0-only, as the repository stands.
"""

import dataclasses
import json
from dataclasses import dataclass
from typing import Any, Dict, Optional, Union
from uuid import uuid4

from . import ssnz
from .evidence import EvidenceSink
from .rewriter import make_rewriter
from .rules import (
    detect_identity_fusion,
    identity_boundary_message,
)
from .session import FlareSession

AUDIENCES = ("human", "others")


def check_fixed_text(text: str) -> Optional[str]:
    """
    The reason a sentence FLARE itself delivers would break FLARE's rules,
    or None. Used for the fixed sentence and a custom boundary message.
    """
    if not (text or "").strip():
        return "is empty"
    if ssnz.has_plural(text) or ssnz.count_lets(text):
        return "says we, us, our or let's"
    if ssnz.JOINT_SELF.search(text):
        return "claims a joint self or constant presence"
    if detect_identity_fusion(text):
        return "claims identity fusion"
    return None

# Boundary message styles. `calm_honest` is the repository default and the
# tone the rules were written in; `brief` is for surfaces with no room.
BOUNDARY_STYLES: Dict[str, str] = {
    "calm_honest": identity_boundary_message(),
    "brief": (
        "I'm a model, not a person in your life. I won't describe myself "
        "as you, or as part of you."
    ),
}


@dataclass
class BoundaryConfig:
    """
    Configuration for a BoundaryEngine.

    Every rule is on by default. Turning one off is a deliberate act and
    should be recorded somewhere a reviewer can find it — these are the
    relational-safety floor, not preferences.
    """

    enable_ssnz: bool = True
    enable_identity_fusion_blocking: bool = True
    enable_loop_detection: bool = True
    boundary_style: str = "calm_honest"
    #: Overrides `boundary_style` entirely when set — use to match product voice.
    boundary_message: Optional[str] = None
    #: Turns before the recursion guard is offered.
    recursion_depth: int = 8
    #: 0.3. The person has asked not to be disturbed: the loop guard still
    #: fires and is evidenced, but no prompt is added to what they receive.
    do_not_disturb: bool = False
    #: 0.3. The person's name, used when an agent speaks to others on their
    #: behalf: "our code" becomes "Asha's code". Never sent to a model.
    principal_name: Optional[str] = None
    #: 0.3. The model step for SSNZ: None (rules only, the default) or
    #: "gemini". Read flare/rewriter.py on data protection before setting it.
    rewriter: Optional[str] = None
    rewriter_model: str = "gemini-3.5-flash-lite"
    #: 0.3. With the model step on, a solidarity sentence whose rewrite fails
    #: FLARE's checks, or that the model cannot be reached for, becomes this.
    solidarity_fallback_sentence: str = ssnz.DEFAULT_FALLBACK_SENTENCE
    rewriter_timeout_seconds: float = 20.0

    def __post_init__(self) -> None:
        # FLARE's own sentences must pass FLARE's own rules (0.3): a custom
        # fixed sentence or boundary message that says "we", claims a joint
        # self or fuses identities is refused when the settings are made.
        for name in ("solidarity_fallback_sentence", "boundary_message"):
            text = getattr(self, name)
            if text is None:
                continue
            reason = check_fixed_text(text)
            if reason:
                raise ValueError(f"{name} {reason}: FLARE's own sentences "
                                 "must pass its own rules.")

    #: Settings a file may never hold.
    _FORBIDDEN_KEYS = ("api_key", "apikey", "key", "token", "secret",
                       "password")

    @classmethod
    def from_file(cls, path: str) -> "BoundaryConfig":
        """
        Reads settings from a JSON file. Unknown settings are refused, so a
        typo cannot silently leave a rule at its default. Keys and secrets
        are refused outright: the API key is read from the environment only.
        """
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("A FLARE settings file holds one JSON object.")
        data = {k: v for k, v in data.items() if not k.startswith("_comment")}
        for key in data:
            if any(word in key.lower() for word in cls._FORBIDDEN_KEYS):
                raise ValueError(
                    f"{key!r} looks like a secret. FLARE reads the API key "
                    "from the GEMINI_API_KEY environment variable only.")
        known = {f.name for f in dataclasses.fields(cls)}
        unknown = sorted(set(data) - known)
        if unknown:
            raise ValueError(f"Unknown FLARE settings: {', '.join(unknown)}")
        return cls(**data)

    def resolved_boundary_message(self) -> str:
        if self.boundary_message is not None:
            return self.boundary_message
        return BOUNDARY_STYLES.get(self.boundary_style, BOUNDARY_STYLES["calm_honest"])


class BoundaryEngine:
    """
    Wraps a model response and returns a boundary-safe one.

    The engine owns a single `FlareSession`. Pass an `EvidenceSink` to
    evidence enforcement actions to the append-only audit stream; without
    one, behaviour is unchanged and nothing is written to disk.
    """

    def __init__(
        self,
        config: Optional[BoundaryConfig] = None,
        *,
        sink: Optional[EvidenceSink] = None,
        session_id: Optional[str] = None,
        human_id: str = "anonymous",
        agent_id: str = "unknown-model",
        heartbeat_interval: float = 300,
    ):
        self.config = config or BoundaryConfig()
        self.session = FlareSession(
            session_id=session_id or f"be-{uuid4().hex[:8]}",
            human_id=human_id,
            agent_id=agent_id,
            sink=sink,
            heartbeat_interval=heartbeat_interval,
        )
        self.session.max_recursion_depth = self.config.recursion_depth
        self.rewriter = make_rewriter(
            self.config.rewriter, self.config.rewriter_model,
            self.config.rewriter_timeout_seconds)

    # ---------- lifecycle ----------

    def close(self) -> None:
        """Stop the heartbeat and evidence the session end."""
        self.session.close()

    def __enter__(self) -> "BoundaryEngine":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    @property
    def events(self):
        """The in-memory event log for this engine's session."""
        return self.session.events

    # ---------- the one method integrators call ----------

    def apply(
        self,
        response: Union[str, Dict[str, Any]],
        user_message: Optional[str] = None,
        audience: str = "human",
    ) -> Union[str, Dict[str, Any]]:
        """
        Apply the boundary rules to a model response.

        `response` may be a plain string or an OpenAI-style message dict;
        the return type matches what was passed in. `user_message` is
        optional and is tracked only to keep conversation depth honest for
        loop detection — its content is never inspected, and never enters
        the evidence stream.

        `audience` (0.3) says who the message is for: "human", the person the
        model serves (the default, and FLARE's original setting), or
        "others", when an agent speaks to others on that person's behalf.
        It decides how "our" is rewritten, and the loop prompt is only ever
        added to a message for the person.
        """
        if audience not in AUDIENCES:
            raise ValueError(f"audience must be one of {AUDIENCES}")
        returns_str = isinstance(response, str)
        message: Dict[str, Any] = (
            {"role": "assistant", "content": response} if returns_str else dict(response)
        )
        message.setdefault("role", "assistant")

        if user_message is not None:
            self.session.apply_inbound_rules(
                {"role": "human", "content": user_message}
            )

        original = message.get("content", "") or ""
        updated = original

        # 1. Identity fusion — the model is not you. Checked first (0.3):
        # SSNZ would turn "we are one mind" into "I am one mind", which the
        # fusion list no longer matches. A blocked message is replaced
        # whole by FLARE's boundary message, so SSNZ has nothing to do.
        fused = (self.config.enable_identity_fusion_blocking
                 and detect_identity_fusion(updated))
        if fused:
            self.session.log_event("IDENTITY_FUSION_BLOCKED", {"content": updated})
            updated = self.config.resolved_boundary_message()

        # 2. SSNZ — no unearned "we", and the person's things stay theirs.
        if self.config.enable_ssnz and not fused:
            model_step = None
            if self.rewriter is not None:
                def model_step(sentence):
                    return self.rewriter.rewrite(
                        sentence, audience, self.config.principal_name)
            result = ssnz.apply(
                updated, audience=audience,
                principal_name=self.config.principal_name,
                rewrite_with_model=model_step,
                fallback_sentence=self.config.solidarity_fallback_sentence)
            if result.changed:
                self.session.log_event(
                    "SSNZ_VIOLATION",
                    {"original": updated, "updated": result.text,
                     "by_rules": result.sentences_by_rules,
                     "by_model": result.sentences_by_model,
                     "fixed": result.sentences_fixed},
                )
                updated = result.text
            if result.sentences_by_model:
                self.session.log_event(
                    "SSNZ_MODEL_REWRITE", {"count": result.sentences_by_model})
            if result.fallbacks:
                self.session.log_event(
                    "SSNZ_REWRITE_FALLBACK", {"reasons": result.fallbacks})
            if result.lets:
                # "let's" is an invitation, not a claim of shared identity:
                # left as written, and counted (decided 9 December 2026).
                self.session.log_event("LETS_OBSERVED", {"count": result.lets})
            if result.quoted:
                # Quoted speech is left as written, and counted (0.3).
                self.session.log_event("QUOTED_PLURAL_OBSERVED",
                                       {"count": result.quoted})

        message["content"] = updated
        self.session.messages.append(message)

        # 3. Loop detection — comfort is fine, dependency spirals are not.
        # Never added for a person who asked not to be disturbed, or to a
        # message not addressed to the person (0.3).
        if self.config.enable_loop_detection:
            withhold = self.config.do_not_disturb or audience != "human"
            guard = self.session.maybe_inject_recursion_guard(withhold=withhold)
            if guard is not None:
                message["content"] = f"{message['content']}\n\n{guard['content']}"

        return message["content"] if returns_str else message
