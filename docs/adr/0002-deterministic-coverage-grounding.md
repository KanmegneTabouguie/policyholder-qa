# AD-0002 — Deterministic coverage lookup is authoritative

- **Status:** Accepted (2026-12-10)
- **Relates to:** AD-0004 (forced schema), AD-0007 (guard), AD-0008 (abstain/escalate)

## Context

"Am I covered?" is a question whose wrong answer has real consequences. A generative model that
decides coverage from its own judgement can hallucinate a plausible but wrong verdict.

## Decision

The **covered/not_covered verdict is a deterministic lookup** (`get_coverage`) over the structured
policy record. The LLM only **chooses which peril to look up** and **explains + cites** the result;
it never emits the verdict itself. Code (the guard, AD-0007) is the only thing that can turn a
lookup into an affirmative answer.

## Why

- Structural no-hallucination: the agent cannot assert coverage it did not look up.
- The authoritative fact lives in one deterministic place, testable without the LLM.
- Matches reality: insurers read coverage from a system of record, not from model opinion.

## Consequences

- (+) Every affirmative answer is backed by a clause; false answers are a code bug, not a model mood.
- (+) The core is fully testable offline (the false-answer gate, AD-0008).
- (-) The agent can only answer what the policy record encodes; richer interpretation escalates.

## Alternatives considered

1. **LLM emits a structured coverage verdict.** Rejected: moves the authoritative decision into a
   stochastic component; citations would decorate, not constrain.
2. **Retrieval over policy wording (RAG) + LLM reading.** Deferred to Project #10: adds retrieval
   error on top of generation error; the structured record is the stronger ground truth here.
