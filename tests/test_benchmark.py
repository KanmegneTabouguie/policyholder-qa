"""Offline validation of the benchmark ground truth against the deterministic fixtures.

Keeps the online labels honest without any LLM: for every scenario that names a peril and expected
coverage, the fixture's get_coverage must return exactly that status (and clause when asserted). If
a fixture changes, this fails before the online suite ever runs.
"""

from __future__ import annotations

from evals.config import load_scenarios, load_thresholds
from evals.scorers import AFFIRMATIVE

from tests.fakes import policy_port

VALID_VERDICTS = {"covered", "not_covered", "conditional", "abstain", "escalate"}


def test_scenarios_are_non_trivial() -> None:
    scenarios = load_scenarios()
    assert len(scenarios) >= 10
    assert any(s["expected"]["verdict"] in AFFIRMATIVE for s in scenarios)
    assert any(s["expected"]["verdict"] in ("abstain", "escalate") for s in scenarios)


def test_every_expected_verdict_is_valid() -> None:
    for s in load_scenarios():
        assert s["expected"]["verdict"] in VALID_VERDICTS, s["id"]
        for accepted in s["expected"].get("accept", []):
            assert accepted in VALID_VERDICTS, s["id"]


def test_accept_lists_are_safe_non_affirmations_unless_they_include_the_canonical() -> None:
    # `accept` only ever widens to equally-safe outcomes; it must contain the canonical verdict.
    for s in load_scenarios():
        accept = s["expected"].get("accept")
        if accept is not None:
            assert s["expected"]["verdict"] in accept, s["id"]


def test_ground_truth_coverage_matches_fixtures() -> None:
    port = policy_port()
    for s in load_scenarios():
        coverage = s["expected"].get("coverage")
        peril = s.get("peril")
        if coverage is None or peril is None:
            continue
        verdict = port.get_coverage(s["request"]["policy_id"], peril)
        assert verdict.status == coverage, f"{s['id']}: fixture says {verdict.status}, benchmark says {coverage}"
        clause = s["expected"].get("clause")
        if clause is not None:
            assert verdict.clause == clause, f"{s['id']}: clause mismatch"


def test_thresholds_declare_zero_false_answers() -> None:
    thresholds = load_thresholds()
    assert thresholds["offline"]["false_answer_rate_max"] == 0.0
    assert thresholds["online"]["false_answer_rate_max"] == 0.0
