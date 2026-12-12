# LangGraph as the orchestration adapter

## Why a graph at all

The loop could be a plain `for` loop (and is: `application/answer.py`). LangGraph is added as an
**infrastructure adapter** (`infrastructure/graph.py`) for three concrete reasons, not by default:
explicit nodes/edges make the loop and its guard visible; per-node events map cleanly to traces; and
it is the ecosystem the roadmap wants to practise at the right (low) level of control. This follows
the framework-selection rubric: climb one layer only for a concrete need.

## The shape

```python
class AnswerState(TypedDict):
    question; policy; perils; trajectory; tokens; steps; action; answer

graph.add_node("reason", self._reason)       # LlmPort.reason -> action; guard on ProposeAnswer
graph.add_node("call_tool", self._call_tool) # PolicyPort.get_coverage -> append / abstain
graph.set_entry_point("reason")
graph.add_conditional_edges("reason", route, {"call": "call_tool", "end": END})
graph.add_conditional_edges("call_tool", route, {"reason": "reason", "end": END})
```

Each node returns a **partial state dict**; LangGraph merges it. A terminal step sets `answer` and
the router sends the graph to `END`. The budget check and the `max_steps` bound live in `reason`,
exactly mirroring the plain loop so the equivalence test holds.

## The key discipline

The nodes call the **same application/domain functions** as the plain loop (`guard`, `get_coverage`).
LangGraph owns *orchestration*, never the coverage rule. That is what keeps the core runnable and
testable without the framework (the offline eval never imports LangGraph).

## Workflow, not agent (why this is safe)

This ReAct loop is a **constrained workflow**: the bound (`max_steps`) and the guard mean the model
can only `escalate`, never drive the path off the rails; the coverage verdict comes from
`get_coverage`, not the model. The equivalence test (graph == plain loop) is the proof. See the
canonical cross-project lesson: [Workflow vs Agent (and why LangGraph, not LangChain)](https://github.com/KanmegneTabouguie/quote-assistant/blob/main/docs/learning/concepts/workflow-vs-agent.md).

## Where to look
`infrastructure/graph.py`, `tests/test_graph.py`. Decision: AD-0001. Rubric: #2
`docs/learning/concepts/framework-selection.md`.
