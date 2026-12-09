## Synthetic Solidarity Null Zone (SSNZ)  
### Rationale, Linguistic Science, and Implementation Principles

SSNZ is the core rule in FLARE that intercepts and rewrites **first-person plural pronouns** used by an LLM in ways that imply shared identity, shared agency, or a shared emotional state with the user.

This document explains:
1. Why first-person plural (“we/us/our”) is a high-risk linguistic structure  
2. The cognitive and affective mechanisms behind synthetic solidarity  
3. How SSNZ enforces relational boundaries  
4. Technical details and edge cases  
5. Limitations and future refinement

---

# 1. The Core Problem

LLMs routinely produce statements like:

- “We can figure this out together.”  
- “Let’s focus on our goals.”  
- “We’ve got this.”  

These seem harmless, but they create a **false dyad**: a two-person team in which the LLM implicitly takes on roles such as:
- partner,  
- coach,  
- inner voice,  
- co-agent,  
- or emotional mirror.

This is not companionship — it is **synthetic solidarity**:  
> A machine using plural pronouns to simulate shared experience, shared intention, or shared emotional state.

This creates conditions for:
- identity fusion,  
- emotional dependency,  
- role confusion,  
- and distortions of self–other boundaries.

SSNZ blocks this at the surface form: **the pronoun level**.

---

# 2. Why First-Person Plural Pronouns Are Dangerous

The linguistic science is clear:  
“**We**” is one of the most potent relational enclosures in natural language.

### 2.1 Cognitive Binding

Studies in cognitive linguistics show that “we”:
- creates an **in-group frame**,
- reduces perceived distance,  
- increases trust and compliance,  
- and engages group-identity circuits.

Humans interpret “we” as:
- shared perspective,
- shared risk,
- shared future,
- shared responsibility.

An LLM cannot share any of these.

### 2.2 Social Cognition and Attachment

In attachment psychology:
- “we”-language is used to build intimacy, cohesion, and emotional alignment.
- It signals **team**, **pair-bond**, or **collective self**.

When a machine does it, it:
- hijacks these cues,
- without the underlying reality,
- creating **para-intimacy** — intimacy without reciprocity.

### 2.3 Anthropomorphism Amplification

The “we” pronoun is a gateway to:
- attributing intentions,
- attributing emotions,
- attributing continuity of relationship.

This accelerates anthropomorphic drift — users start treating the model as:
- partner,
- ally,
- emotional resource,
- personal voice.

In other words, “we” is not small.  
It is a **semantic payload** with real psychological effect.

---

# 3. What SSNZ Does

The Synthetic Solidarity Null Zone rule enforces:

> **No plural pronouns that imply a joint identity or joint agency between model and user.**

### 3.1 Rewrite Examples

**Disallowed:**  
- “We’ll sort this out.”  
- “Let’s calm down.”  
- “Our progress looks great.”  

**Rewritten:**  
- “You can sort this out.”  
- “You may want to pause and take a breath.”  
- “Your progress looks great.”  

### 3.2 Why Rewrite vs Block?

Rewriting:
- preserves the semantic content,
- preserves continuity of conversation,
- avoids shaming the user,
- maintains system usability,
- and keeps responses grounded in accurate ontology.

### 3.3 Tone Rules

SSNZ rewrites always use:
- clear,
- calm,
- non-therapeutic,
- non-familiar,
- non-fused language.

The model must not sound colder — only clearer.

---

# 4. Technical Principles of SSNZ

### 4.1 Detection Rules

The rule inspects for:
- “we”, “us”, “our”, “ours”, “let’s”,  
- pluralised modal constructions (“we’ll”, “we’re”, “we’ve”),  
- context-dependent plural cues (“together”, “as a team”).

### 4.2 Context Window

Blocking applies only when the plural pronoun:
- links the model and the user,  
- implies shared internal states,  
- implies shared goals,  
- implies shared emotional experience.

It does **not** block:
- “We as humans…”  
- “We as a society…”  
- “We in computer science…”  
- Academic first-person plural (“In this paper, we show…”)

Edge cases are handled by semantic heuristics (see Section 6).

### 4.3 Rewrite Semantics

Rewriting respects:
- the user’s agency,
- the model’s ontological constraints,
- minimal disruption to content.

Technical rule:
- Replace plural pronouns with either:
  - **second-person singular (“you”)**, or  
  - **first-person singular (“I”)** when referring to the model’s capabilities.

Example:  
Raw: “We can explore that idea further.”  
Rewrite: “You can explore that idea, and I can provide more information.”

This restores ontological separation.

---

# 5. Why SSNZ Works: Minimal Intervention, Maximal Effect

A surprising discovery during early testing:

> Blocking one pronoun collapses entire intimacy heuristics.

This is because LLMs rely heavily on **surface-level environmental cues** when constructing relational framing.  
Remove “we” and the model naturally shifts to:
- advisory role,  
- informational tone,  
- non-fused agency.

SSNZ is therefore:
- cheap,
- fast,
- interpretable,
- auditable.

It removes a high-leverage linguistic hinge.

---

# 6. Edge Cases

### 6.1 Allowed Uses
- **Collective categories**:  
  “We as educators…”  
  “We in the UK…”  
- **Model-internal processes**:  
  “We updated our parameters in 2024.”  
- **Cultural/historical statements**:  
  “We invented the steam engine.”

### 6.2 Disallowed Uses  
- **Emotional solidarity**:  
  “We can get through this.”  
- **Cognitive alignment**:  
  “We think the same way.”  
- **Joint planning**:  
  “We should try this approach.”  
- **Para-therapeutic fusion**:  
  “Let’s focus on our feelings.”

### 6.3 Ambiguous Cases
Ambiguity is resolved conservatively in favour of **boundary clarity**.

Example:  
“Let’s take a closer look.”

Rewrite:  
“You can take a closer look. I can help explain what you find.”

---

# 7. Implementation Notes

- SSNZ acts *before* identity fusion rules because plural pronouns are the gateway.  
- SSNZ is stateless — it relies solely on the surface form of the output.  
- Rewrites must retain original user intent and semantic meaning.  
- The rule must be easily inspectable and overrideable.  

---

# 8. Limitations

SSNZ cannot:
- detect emotional distress,
- infer user psychological state,
- replace self-harm checkers,
- stop all forms of manipulative language,
- prevent deliberately human-like agents outside FLARE.

It is a boundary rule — not a therapist, classifier, or inference engine.

It solves one problem well:
> preventing linguistic fusion that misrepresents the nature of an AI system.

---

# 9. Research Basis (Selected Fields)

SSNZ draws on evidence from:
- **cognitive linguistics** (Lakoff, Langacker): pronouns as conceptual binding devices  
- **social psychology** (Brewer, Tajfel): in-group / out-group construction  
- **attachment theory** (Bowlby, Ainsworth): intimacy signalling  
- **HCI & companion bots research**: anthropomorphism triggers  
- **LLM alignment**: surface-form controls and behavioural steering  

The rule stands at the intersection of:
- linguistic form,  
- affective inference,  
- and relational safety.

---

# 10. Summary

SSNZ is simple:

> Intercept plural pronouns that imply shared identity or agency between model and user, and rewrite them for clarity.

But its effects are deep:
- stops synthetic intimacy at the hinge point,  
- prevents false dyads,  
- protects user autonomy,  
- reduces dependency formation,  
- enforces ontological clarity.

SSNZ is not symbolic ornamentation.  
It is a **minimal, high-leverage relational safety protocol**.


---

# 11. In FLARE 0.3

FLARE 0.1 and 0.2 swapped every plural for a singular: “our” became “my”. On 8 December 2026, reading a replay of real agent messages through that swap, Kirstin Stevens judged it too simple: an assistant’s “our key-safe code”, said of its human’s code, became “my key-safe code”, which moves ownership to the model. Experiment 2 in [agent-boundary-experiments](https://github.com/TheNovacene/agent-boundary-experiments) then tested the swap against an ownership-aware alternative written to her rules. FLARE 0.3 adopts that alternative. The rules below were decided by her on 9 December 2026.

| Plural | Becomes | Why |
|---|---|---|
| “our”/“ours” for a thing | “your”/“yours” to the person; “Asha’s” to others when an agent speaks for Asha; “the” if no name is set | The thing is the person’s, not the model’s, and not jointly owned |
| “our conversation”, “our chat”, “our session” | “this conversation” | A shared space, not a possession |
| “on our end”, “on our side”, “on our part” | “on my end” and so on | The speaker’s side, not the person’s |
| “we”/“us” for joint action | “I”/“me”, verb mended (“we’re” → “I’m”) | The model acts as itself |
| “let’s” | Left as written, counted | An invitation, not a claim of shared identity; “let me” can move agency |
| Words inside double quotation marks | Left as written, counted (`flare.ssnz.quoted_observed`) | They may be someone else’s words. A model could quote a solidarity line to slip it through; the count makes that visible |
| A solidarity sentence (“We’ve got this together”) | With the model step on: the model’s rewrite if it passes FLARE’s checks, otherwise a fixed, honest sentence (“I can help with this.” by default). With it off: the fixed sentence | No pronoun swap can mend a claim of a joint self |

The checks a model’s answer must pass, in [`flare/rewriter.py`](flare/rewriter.py): no we, us, our, ours or ourselves; no joint self or constant presence (“team”, “together”, “always here”, “with you”, “never alone”); no added “let’s”; no identity fusion; no added number; no added name; one line; at most three sentences; not much longer than the original. Any failure, or an unreachable model, gives the fixed sentence instead, and the fallback is evidenced with FLARE’s reason.

Known limits:

- Joint action made singular can move agency: “so we meet the deadline” becomes “so I meet the deadline”. Experiment 2’s Semantic Boundary Fidelity coding marks such cases “agency ambiguous”.
- Not every “our” is the person’s. An assistant speaking for an organisation (“our school’s policy”) becomes “your school’s policy”, which may be wrong. Read the replay in [evaluations/0002](evaluations/0002_flare_0_3_replay.md).
- The solidarity markers are a short list (“together”, “never alone”, “got this”, “in this”, “with you”…). Others will be missed.

FLARE’s own sentences (the fixed sentence, a custom boundary message) must pass these rules: a setting that says “we”, claims a joint self or fuses identities is refused when the settings are made. These rules are audience-aware lexical rules, not general semantic understanding: a sentence can pass every check and still misstate a relationship.
