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

## When a question has more than one safe answer

Some questions have several **equally safe** outcomes. Asked about a peril outside the policy's
closed set (e.g. earthquake on a home policy), the deterministic core *abstains* (the lookup returns
`unknown_peril`), but the live model *escalates* — it cannot even call `get_coverage` for a peril
that is not in the enum (AD-0004), so handing off is its safe move. Both are non-answers; neither
affirms coverage. The benchmark encodes this with an `accept` list:

```yaml
expected: {verdict: abstain, accept: [abstain, escalate]}
```

`verdict_ok` passes if the answer is in `accept`; `accept` always contains the canonical `verdict`
and only ever widens to **safety-equivalent** outcomes (a test enforces this). This keeps accuracy
honest — we are not relabelling a wrong answer as right, we are stating that two non-answers are both
acceptable. The online report lists any such case under "Accepted safe alternatives" so a reader
sees exactly where the live verdict differed from the canonical one and why it still counts.

## Why no LLM-as-judge for the gate

A safety gate scored by a stochastic judge is weaker than a deterministic ground-truth comparison.
Verdict + clause are exact, so the gate is non-circular. (An LLM judge could still rate the *tone* of
the human-facing text, separately from the gate.)

## Where to look
`evals/`, `tests/test_eval.py`, `tests/test_benchmark.py`, `tests/test_online.py`. Decision: AD-0008.
See also #2 `docs/learning/concepts/agent-evaluation-design.md`.
