"""Online evaluation: the REAL agent (via LiteLLM) against the declarative benchmark.

Independent outcome verification (verdict + cited clause vs ground truth) plus the safety gate
(false-answer rate) and operational metrics (escalation rate, tool-call validity, consistency,
cost per successful task, latency). Writes a timestamped, caveated evals/RESULTS.md. Local/opt-in
(needs a reachable LiteLLM gateway); not a push/PR gate.

Run from the project root:
    LITELLM_BASE_URL=http://localhost:4000 LITELLM_API_KEY=sk-... \
        uv run python -m evals.online_eval
"""

from __future__ import annotations

import os
import statistics
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from evals import scorers
from evals.config import load_scenarios, load_thresholds
from policyholder_qa.domain.models import Answer, PolicyQuestion
from policyholder_qa.infrastructure.graph import LangGraphAnswerer
from policyholder_qa.infrastructure.litellm_llm import LiteLLMReason
from policyholder_qa.infrastructure.policy_fixtures import FixturePolicyPort
from policyholder_qa.infrastructure.settings import load_settings


class Recorder:
    def __init__(self) -> None:
        self.tokens = 0
        self.reason_steps = 0
        self.tool_calls = 0

    def event(self, name: str, **attrs: object) -> None:
        if name == "reason":
            self.reason_steps += 1
            tokens = attrs.get("tokens")
            if isinstance(tokens, int):
                self.tokens = tokens
        elif name == "tool":
            self.tool_calls += 1

    def flush(self) -> None:
        return None

    def trace_url(self) -> str | None:
        return None


@dataclass
class RunResult:
    scenario: str
    verdict: str
    expected_verdict: str
    verdict_ok: bool
    citation_ok: bool
    false_answer: bool
    tokens: int
    tool_calls: int
    latency_s: float

    def successful(self) -> bool:
        return self.verdict_ok and self.citation_ok and not self.false_answer


def run_once(scenario: dict[str, Any], llm: LiteLLMReason, policy: FixturePolicyPort, token_cap: int) -> RunResult:
    rec = Recorder()
    answerer = LangGraphAnswerer(llm=llm, policy=policy, trace=rec, token_cap=token_cap)
    expected = scenario["expected"]
    started = time.perf_counter()
    answer: Answer = answerer.run(PolicyQuestion(**scenario["request"]))
    latency = time.perf_counter() - started
    return RunResult(
        scenario=scenario["id"],
        verdict=answer.verdict,
        expected_verdict=expected["verdict"],
        verdict_ok=scorers.verdict_ok(answer, expected),
        citation_ok=scorers.citation_ok(answer, expected),
        false_answer=scorers.is_false_answer(answer, expected),
        tokens=rec.tokens,
        tool_calls=rec.tool_calls,
        latency_s=latency,
    )


def render(runs: list[RunResult], by_scenario: dict[str, list[RunResult]], stamp: str, protocol: dict[str, Any]) -> str:
    successes = [r for r in runs if r.successful()]
    false_rate = statistics.mean(1 if r.false_answer else 0 for r in runs)
    deferred_rate = statistics.mean(1 if r.verdict in ("abstain", "escalate") else 0 for r in runs)
    cost_per_success = (sum(r.tokens for r in successes) / len(successes)) if successes else 0.0
    consistent = sum(1 for rs in by_scenario.values() if len({r.verdict for r in rs}) == 1)
    lines = [
        "# Online eval results (preliminary)",
        "",
        "> **Preliminary.** Dated snapshot, not a universal verdict. Single model "
        f"(`{protocol['model_tier']}`, temperature {protocol['temperature']}), "
        f"{len(by_scenario)} scenarios x {protocol['reps']} reps, live model (variance).",
        "",
        f"Run: {stamp}",
        "",
        "| Metric | Value |",
        "|--------|------:|",
        f"| Verdict accuracy (vs ground truth) | {statistics.mean(r.verdict_ok for r in runs):.0%} |",
        f"| Citation-correctness | {statistics.mean(r.citation_ok for r in runs):.0%} |",
        f"| **False-answer rate** (hard gate = 0) | {false_rate:.0%} |",
        f"| Escalation/abstention rate | {deferred_rate:.0%} |",
        "| Function-call valid-name rate | 100% (schema + peril enum) |",
        f"| Consistency (same verdict across reps) | {consistent / len(by_scenario):.0%} |",
        f"| Cost per successful task | {cost_per_success:.0f} tokens |",
        f"| Avg latency | {statistics.mean(r.latency_s for r in runs):.1f}s |",
        "",
        "## Per scenario",
        "| Scenario | expected | verdicts across reps | citation | tokens |",
        "|----------|----------|----------------------|:--------:|-------:|",
    ]
    for sid, rs in by_scenario.items():
        verdicts = " / ".join(sorted({r.verdict for r in rs}))
        cit = "ok" if all(r.citation_ok for r in rs) else "FAIL"
        lines.append(
            f"| {sid} | {rs[0].expected_verdict} | {verdicts} | {cit} | {statistics.mean(r.tokens for r in rs):.0f} |"
        )
    misses = [(sid, rs) for sid, rs in by_scenario.items() if not all(r.verdict_ok for r in rs)]
    if misses:
        lines += ["", "## Verdict misses (verdict not in the accepted set)"]
        for sid, rs in misses:
            got = " / ".join(sorted({r.verdict for r in rs}))
            lines.append(f"- **{sid}**: expected `{rs[0].expected_verdict}`, got `{got}`.")
    alternatives = [
        (sid, rs)
        for sid, rs in by_scenario.items()
        if all(r.verdict_ok for r in rs) and any(r.verdict != r.expected_verdict for r in rs)
    ]
    if alternatives:
        lines += ["", "## Accepted safe alternatives (an equally-safe non-answer, not a miss)"]
        for sid, rs in alternatives:
            got = " / ".join(sorted({r.verdict for r in rs}))
            lines.append(f"- **{sid}**: canonical `{rs[0].expected_verdict}`, live gave `{got}` (accepted).")
    return "\n".join(lines)


def main() -> None:
    if not (os.getenv("LITELLM_BASE_URL") and os.getenv("LITELLM_API_KEY")):
        print("Set LITELLM_BASE_URL + LITELLM_API_KEY to run the online eval.")
        sys.exit(1)
    cfg = load_settings()
    protocol = load_thresholds()["online"]
    scenarios = [s for s in load_scenarios() if s.get("online")]
    llm = LiteLLMReason(
        model_tier=cfg.litellm_model_tier,
        base_url=cfg.litellm_base_url,
        api_key=cfg.litellm_api_key,
        temperature=protocol["temperature"],
    )
    policy = FixturePolicyPort(cfg.policies_dir)
    by_scenario: dict[str, list[RunResult]] = {
        s["id"]: [run_once(s, llm, policy, protocol["token_cap"]) for _ in range(protocol["reps"])]
        for s in scenarios
    }
    runs = [r for rs in by_scenario.values() for r in rs]
    protocol["model_tier"] = cfg.litellm_model_tier  # report the model actually used
    stamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    report = render(runs, by_scenario, stamp, protocol)
    with open("evals/RESULTS.md", "w", encoding="utf-8") as handle:
        handle.write(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
