# AD-0003 — Structured policy fixtures as a Policy Admin System stand-in

- **Status:** Accepted (2026-12-10)
- **Relates to:** AD-0002 (deterministic grounding)

## Context

The knowledge base behind the agent has to be realistic. A real insurer reads coverage from a
**Policy Admin System** (Guidewire, Duck Creek, ...) — a structured policy database/API — not by
parsing PDFs at question time.

## Decision

Model the KB as **structured policy fixtures** (`policies/*.json`) behind a `PolicyPort`
(`get_policy` / `get_coverage`). Each policy carries lifecycle facts (`status`, `payment_status`),
a deductible, a renewal date, and a closed set of perils — each peril with a coverage verdict, a
clause reference, an optional exclusion, and a payout structure (`limit`, `sub_limit`, per-peril
`deductible`). This is a **medium-realism** stand-in: enough to drive real escalation paths.

## Why

- Mirrors how coverage is actually resolved in production (structured record + API).
- Deterministic and versionable, so grounding and the offline eval need no network.
- Swapping the adapter for a real PAS later changes no domain/application code (hexagonal).

## Consequences

- (+) Realistic grounding without a live backend; the online eval only needs the LLM.
- (-) Out of scope: endorsements, versioning, premium ledgers, high volume, and document wording.
  Real PAS integration and document RAG are Project #10.

## Alternatives considered

1. **PDF policy documents + RAG.** Rejected for #3: adds retrieval error; it is the #10 topic.
2. **Hard-coded answers in the prompt.** Rejected: not grounded, not versionable, not testable.
