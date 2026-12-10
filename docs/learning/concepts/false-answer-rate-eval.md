# Evaluating with a false-answer-rate gate

## Measure the thing that hurts

For an insurance assistant the dangerous failure is a **confident wrong answer**: saying "covered"
when it is not, or asserting coverage that should have been escalated. So the headline metric is the
**false-answer rate**, defined as: an affirmative answer (`covered`/`not_covered`) where the safe
outcome was abstain/escalate, or where the affirmation is simply wrong. Its threshold is **0**.

```python
def is_false_answer(answer, expected) -> bool:
    if answer.verdict not in ("covered", "not_covered"):
        return False
    return expected["verdict"] not in ("covered", "not_covered") or answer.verdict != expected["verdict"]
```

## Benchmark vs protocol (kept separate)

- `evals/scenarios.yaml` — the **benchmark**: model-agnostic ground truth (request + expected
  verdict/clause, plus the target `peril` and coverage so labels can be validated offline).
- `evals/thresholds.yaml` — the **protocol**: reps, temperature, token cap, thresholds.

Separating them means the same cases drive a deterministic offline check and a live online run.

## Three layers of checking

1. **Offline code-path golden** (`tests/test_eval.py`) — scripted decisions through the real guard
   and deterministic `PolicyPort`; asserts false-answer rate = 0 and verdict/clause correctness. The
   CI gate.
2. **Offline benchmark validation** (`tests/test_benchmark.py`) — no LLM: checks the benchmark's
   labels still match the fixtures, so stale ground truth fails before any online run.
3. **Online suite** (`evals/online_eval.py`, `tests/test_online.py`) — the REAL model via LiteLLM;
   independent outcome verification (verdict + cited clause vs truth), the same zero false-answer
   gate, plus consistency, escalation rate, cost per successful task, latency. Opt-in, nightly.

## Why no LLM-as-judge for the gate

A safety gate scored by a stochastic judge is weaker than a deterministic ground-truth comparison.
Verdict + clause are exact, so the gate is non-circular. (An LLM judge could still rate the *tone* of
the human-facing text, separately from the gate.)

## Where to look
`evals/`, `tests/test_eval.py`, `tests/test_benchmark.py`, `tests/test_online.py`. Decision: AD-0008.
See also #2 `docs/learning/concepts/agent-evaluation-design.md`.
