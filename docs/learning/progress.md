# Progress — policyholder-qa (#3)

Competency tracker. A level moves only on evidence (a passed exercise or assessment), not assertion.

| Skill | Level | Evidence |
|-------|-------|----------|
| ReAct loop (reason/act/observe) + bounded loop | Working | `application/answer.py`, `infrastructure/graph.py`, `tests/test_graph.py` (graph ≡ plain loop) |
| Deterministic grounding + guard rail | Working | `application/guard.py`, `tests/test_eval.py` (false-answer rate = 0) |
| Abstention / escalation design | Working | in-force + payout gates, `tests/test_answer.py` |
| LangGraph orchestration adapter | Working | `infrastructure/graph.py` (StateGraph), equivalence test |
| LiteLLM tool-calling (forced schema, peril enum) | Working | `infrastructure/litellm_llm.py`, `tests/test_litellm.py` |
| Prompt-injection boundary (question as data) | Working | AD-0005, `injection-attempt-still-grounded` scenario |
| Evaluation (offline gate + online suite) | Working | `tests/test_eval.py`, `tests/test_benchmark.py`, `evals/online_eval.py` |
| Observability (Langfuse tracing) | Partial | `infrastructure/langfuse_trace.py` (no-op default); not yet exercised against a live Langfuse |
| FinOps measurement (token bench) | Not started | planned, mirrors #2 `bench/` |

## Next to practice
- Run the online suite against a live LiteLLM gateway; record `evals/RESULTS.md`.
- Add a token/cost bench (`bench/`) like #2 and an ADR if the numbers change a decision.
