# Learning docs: policyholder-qa (#3)

Knowledge transfer tied to the real code of this repo: how the ReAct answer loop, the deterministic
coverage grounding, and the safety gates actually work, so the engineer can reproduce and extend
them without an AI agent.

## Concepts (write-once, reused across missions)
- [ReAct loop, grounding and abstention](concepts/react-grounding-and-abstention.md)
- [LangGraph as the orchestration adapter](concepts/langgraph-answer-loop.md)
- [Policy Admin System stand-in (structured coverage)](concepts/policy-admin-system-standin.md)
- [Evaluating with a false-answer-rate gate](concepts/false-answer-rate-eval.md)

## Missions
- [MISSION-001: MVP core (loop + guard + deterministic coverage)](missions/MISSION-001/mission.md)
- [MISSION-002: live adapters (LangGraph + LiteLLM + Streamlit + online eval)](missions/MISSION-002/mission.md)

## See also
- Decisions: [../adr/](../adr/README.md)
- Architecture: [../architecture.md](../architecture.md) ([fr](../architecture.fr.md))
- Framework choice rationale: #2 `docs/learning/concepts/framework-selection.md` (the rubric this
  project follows).
- Workflow vs Agent (and why LangGraph, not LangChain): the canonical cross-project lesson lives in #2,
  [docs/learning/concepts/workflow-vs-agent.md](https://github.com/KanmegneTabouguie/quote-assistant/blob/main/docs/learning/concepts/workflow-vs-agent.md)
  (#3's ReAct loop is a constrained workflow).
