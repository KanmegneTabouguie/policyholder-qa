# Architecture Decision Records

Short, code-verifiable decisions for policyholder-qa (#3). AD-0001 to AD-0010 map to the
architecture ([../architecture.md](../architecture.md)); written as they are implemented.

| ID | Decision | Status |
|----|----------|--------|
| [AD-0001](0001-langgraph-for-orchestration.md) | LangGraph for the ReAct loop (adapter; plain loop kept as reference) | Accepted |
| [AD-0002](0002-deterministic-coverage-grounding.md) | Deterministic coverage lookup is authoritative; the LLM only chooses + explains | Accepted |
| [AD-0003](0003-policy-admin-system-standin.md) | Structured policy fixtures as a Policy Admin System stand-in (not PDF/RAG) | Accepted |
| [AD-0004](0004-forced-tool-schema-closed-peril-enum.md) | Forced tool-call schema with a closed peril enum | Accepted |
| [AD-0005](0005-untrusted-question-boundary.md) | The policyholder's question is untrusted data, not instructions | Accepted |
| [AD-0006](0006-litellm-gateway.md) | LiteLLM gateway; default tier-premium = anthropic/sonnet | Accepted |
| [AD-0007](0007-guard-rail-and-bounded-loop.md) | Guard rail + bounded loop + in-force & payout gates | Accepted |
| [AD-0008](0008-abstain-escalate-zero-false-answers.md) | Abstain/escalate over answering; false-answer rate = 0 hard gate | Accepted |
| [AD-0009](0009-prompt-versioning-in-git.md) | Prompts code-versioned in git; traces tagged with the prompt version | Accepted |
| [AD-0010](0010-deterministic-temperature.md) | Deterministic tool selection (temperature = 0) | Accepted |
