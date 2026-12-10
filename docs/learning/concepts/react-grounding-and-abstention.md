# ReAct loop, grounding, and abstention

## The idea

A **ReAct** agent alternates *reasoning* ("which fact do I need?") and *acting* (calling a tool),
observing each result before deciding the next step. Here the loop is small and explicit:

```
reason -> (get_coverage | propose_answer | escalate)
  get_coverage -> observe the CoverageVerdict -> reason again
  propose_answer -> guard -> Answer (or escalate)
  escalate -> Answer(escalate)
```

In this repo the loop lives twice, on purpose:
- `application/answer.py` — the plain, framework-free reference loop.
- `infrastructure/graph.py` — the same steps as a LangGraph `StateGraph` (the runtime).
`tests/test_graph.py` asserts they produce the **same Answer**.

## Grounding (why it can't hallucinate coverage)

The verdict is **not** the model's opinion. The model only chooses which peril to look up and then
*proposes*; the authoritative `covered/not_covered` comes from `get_coverage` (deterministic). The
**guard** (`application/guard.py`) accepts an affirmative answer only if a matching `get_coverage`
result with a clause is in the trajectory — and `domain/grounding.py` re-checks that an affirmative
`Answer` always carries a citation. So "no uncited coverage" is a code invariant, not a hope.

## Abstention vs escalation (two different "I won't answer")

- **Abstain** — we could not ground the question at all: unknown policy, or a peril outside the
  policy's closed set. There is nothing to answer.
- **Escalate** — we *could* ground it but must not assert: coverage is conditional/interpretive, the
  policy is not in force, or the claim exceeds the payout cap. A human decides.

Both are safe outcomes. The eval's hard gate (false-answer rate = 0) exists precisely so the agent
prefers these over a confident wrong answer.

## Where to look
`application/answer.py`, `application/guard.py`, `domain/grounding.py`, `domain/models.py`.
Decisions: AD-0002, AD-0007, AD-0008.
