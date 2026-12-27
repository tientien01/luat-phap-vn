"""Step 6 agent metrics: scorer, pass^k, failure classes, selection rule.

Source: docs/plans/completed/m9a-agent-mcp.md "Step 6 detail" (Design, Interface,
`eval/metrics/agent.py`), docs/product/evaluation.md 11.4 and 11.6, and
docs/product/agent.md 17.3. Pure functions: no LLM, no network.
"""

from math import comb
from typing import Any

import pytest

from eval.gold_total import GoldRow, GoldTotal
from eval.metrics.agent import (
    FAILURE_CLASSES,
    TOTAL_KEYS,
    Candidate,
    consistency,
    evidence_recall,
    failure_class,
    pass_at_k,
    pass_hat_k,
    select_config,
    stage_times,
    total_correct,
)
from luatgt.agent.loop import Step

GOLD = GoldTotal(fine_min=2_800_000, fine_max=4_000_000, points=4)
GOLD_OLD = GoldTotal(fine_min=2_800_000, fine_max=4_000_000, points=None)
RIGHT = {"fine_min": 2_800_000, "fine_max": 4_000_000, "points": 4}


# --- total_correct (Interface; 17.3 total rules) --------------------------------


def test_total_keys() -> None:
    assert TOTAL_KEYS == ("fine_min", "fine_max", "points")


def test_total_exact_match_scores_one() -> None:
    assert total_correct(RIGHT, GOLD) == 1.0


@pytest.mark.parametrize("key", TOTAL_KEYS)
def test_total_one_wrong_key_scores_zero(key: str) -> None:
    got = {**RIGHT, key: RIGHT[key] + 1}
    assert total_correct(got, GOLD) == 0.0


@pytest.mark.parametrize("key", TOTAL_KEYS)
def test_total_missing_key_scores_zero(key: str) -> None:
    got = {k: v for k, v in RIGHT.items() if k != key}
    assert total_correct(got, GOLD) == 0.0


def test_total_none_got_scores_zero() -> None:
    assert total_correct(None, GOLD) == 0.0


def test_total_integral_float_equals_int() -> None:
    got = {"fine_min": 2_800_000.0, "fine_max": 4_000_000.0, "points": 4.0}
    assert total_correct(got, GOLD) == 1.0


@pytest.mark.parametrize("bad", [4.5, "4", True, None])
def test_total_non_matching_points_values(bad: Any) -> None:
    assert total_correct({**RIGHT, "points": bad}, GOLD) == 0.0


def test_total_25_vs_variants() -> None:
    gold = GoldTotal(1, 1, 25)
    base = {"fine_min": 1, "fine_max": 1}
    assert total_correct({**base, "points": 25.0}, gold) == 1.0
    for bad in (25.5, "25", True):
        assert total_correct({**base, "points": bad}, gold) == 0.0


def test_total_none_points_match_only_none() -> None:
    assert total_correct({**RIGHT, "points": None}, GOLD_OLD) == 1.0
    assert total_correct({**RIGHT, "points": 0}, GOLD_OLD) == 0.0
    assert total_correct({**RIGHT, "points": 4}, GOLD_OLD) == 0.0


# --- grader sanity: a null run scores 0 on F -------------------------------------


@pytest.mark.parametrize(
    "got",
    [
        None,  # refusal or fallback with no total
        {},  # empty total
        {"fine_min": None, "fine_max": None, "points": None},
        {**RIGHT, "points": None},  # post-2025 gold has points
    ],
)
def test_null_run_scores_zero(got: Any) -> None:
    assert total_correct(got, GOLD) == 0.0


# --- evidence_recall -------------------------------------------------------------


def test_evidence_recall_share_of_gold_seen() -> None:
    assert evidence_recall(["a", "b"], ["a", "x"]) == 0.5
    assert evidence_recall(["a", "b"], iter(["b", "a", "c"])) == 1.0
    assert evidence_recall(["a"], []) == 0.0


def test_evidence_recall_counts_distinct_gold_ids() -> None:
    assert evidence_recall(["a", "a", "b"], ["a"]) == 0.5


def test_evidence_recall_none_without_gold() -> None:
    assert evidence_recall([], ["a"]) is None


# --- stage_times -----------------------------------------------------------------


def step(kind: str, started: float, ended: float) -> Step:
    return Step(0, kind, "n", None, "ok", started, ended)


def test_stage_times_sums_per_kind_with_all_keys() -> None:
    out = stage_times(
        [step("llm", 0.0, 1.0), step("tool", 1.0, 1.25), step("llm", 1.25, 2.5)]
    )
    assert out == {"llm": 2.25, "tool": 0.25, "check": 0.0, "fallback": 0.0}


def test_stage_times_empty_has_all_keys() -> None:
    assert stage_times([]) == {"llm": 0.0, "tool": 0.0, "check": 0.0, "fallback": 0.0}


def test_stage_times_rounds_to_three_places() -> None:
    out = stage_times([step("check", 0.0, 0.123456)])
    assert out["check"] == 0.123


def test_stage_times_unknown_kind_raises() -> None:
    with pytest.raises(ValueError):
        stage_times([step("bogus", 0.0, 1.0)])


# --- pass@k and pass^k -----------------------------------------------------------


def test_pass_hat_k_values() -> None:
    assert pass_hat_k(3, 3, 3) == 1.0
    assert pass_hat_k(3, 2, 3) == 0.0
    assert pass_hat_k(4, 2, 2) == pytest.approx(1 / 6)
    assert pass_hat_k(3, 2, 1) == pytest.approx(2 / 3)


def test_pass_at_k_values() -> None:
    assert pass_at_k(3, 0, 3) == 0.0
    assert pass_at_k(3, 1, 3) == 1.0
    assert pass_at_k(4, 2, 2) == pytest.approx(1 - comb(2, 2) / comb(4, 2))
    assert pass_at_k(3, 1, 1) == pytest.approx(1 / 3)


@pytest.mark.parametrize("fn", [pass_at_k, pass_hat_k])
@pytest.mark.parametrize(
    "n,c,k", [(3, 1, 0), (3, 1, 4), (3, -1, 1), (3, 4, 1), (0, 0, 1)]
)
def test_pass_k_bad_arguments_raise(fn: Any, n: int, c: int, k: int) -> None:
    with pytest.raises(ValueError):
        fn(n, c, k)


# --- consistency -----------------------------------------------------------------


def test_consistency_mean_of_pass_hat_k() -> None:
    trials = {"q1": [True, True, True], "q2": [True, False, True]}
    assert consistency(trials, 3) == pytest.approx(0.5)
    assert consistency(trials, 2) == pytest.approx((1 + 1 / 3) / 2)
    assert consistency(trials, 1) == pytest.approx((1 + 2 / 3) / 2)


def test_consistency_infra_error_counts_as_failure() -> None:
    assert consistency({"q": [True, None, True]}, 3) == 0.0
    assert consistency({"q": [True, None, True]}, 2) == pytest.approx(1 / 3)


def test_consistency_unequal_n_raises() -> None:
    with pytest.raises(ValueError):
        consistency({"a": [True, True], "b": [True]}, 1)


def test_consistency_empty_raises() -> None:
    with pytest.raises(ValueError):
        consistency({}, 1)


# --- failure_class ---------------------------------------------------------------


def row(
    pid: str, lo: int = 800_000, hi: int = 1_000_000, pts: int | None = 4
) -> GoldRow:
    return GoldRow(pid, lo, hi, pts, None, None)


G1, G2 = row("d#1"), row("d#2", 2_000_000, 3_000_000, 2)
GOLD_ROWS = [G1, G2]
PICK1 = {"provision_id": "d#1", "fine_min": 800_000, "fine_max": 1_000_000, "points": 4}
PICK2 = {
    "provision_id": "d#2",
    "fine_min": 2_000_000,
    "fine_max": 3_000_000,
    "points": 2,
}


def fc(**kw: Any) -> str | None:
    args: dict[str, Any] = {
        "status": "answer",
        "fallback_reason": None,
        "gold_rows": GOLD_ROWS,
        "candidate_ids": {"d#1", "d#2"},
        "picked": [PICK1, PICK2],
        "total_ok": False,
    }
    args.update(kw)
    return failure_class(**args)


def test_failure_classes_listed() -> None:
    assert FAILURE_CLASSES == (
        "gold_not_in_candidates",
        "not_picked",
        "wrong_record_data",
        "wrong_total",
        "finish_rejected",
        "fallback",
    )


def test_failure_class_none_when_total_ok() -> None:
    assert fc(total_ok=True) is None
    assert fc(total_ok=True, status="fallback", fallback_reason="rejected") is None


def test_failure_class_rejected_fallback() -> None:
    assert fc(status="fallback", fallback_reason="rejected") == "finish_rejected"


@pytest.mark.parametrize("reason", ["steps", "tokens", "time", "llm_error", None])
def test_failure_class_other_fallback(reason: str | None) -> None:
    assert fc(status="fallback", fallback_reason=reason) == "fallback"


def test_failure_class_fallback_beats_provision_checks() -> None:
    got = fc(status="fallback", fallback_reason="steps", candidate_ids=set(), picked=[])
    assert got == "fallback"


def test_failure_class_gold_not_in_candidates() -> None:
    assert fc(candidate_ids={"d#1"}, picked=[PICK1]) == "gold_not_in_candidates"


def test_failure_class_candidates_check_beats_not_picked() -> None:
    assert fc(candidate_ids=set(), picked=[]) == "gold_not_in_candidates"


def test_failure_class_not_picked() -> None:
    assert fc(picked=[PICK1]) == "not_picked"


def test_failure_class_wrong_record_data() -> None:
    bad = {**PICK2, "fine_max": 3_500_000}
    assert fc(picked=[PICK1, bad]) == "wrong_record_data"
    assert fc(picked=[PICK1, {**PICK2, "fine_min": 1}]) == "wrong_record_data"
    assert fc(picked=[PICK1, {**PICK2, "points": 6}]) == "wrong_record_data"


def test_failure_class_record_data_compared_as_numbers() -> None:
    same = {**PICK2, "fine_max": 3_000_000.0}
    assert fc(picked=[PICK1, same]) == "wrong_total"


def test_failure_class_wrong_total() -> None:
    assert fc() == "wrong_total"


def test_failure_class_extra_picked_row_is_not_record_data() -> None:
    extra = {"provision_id": "d#9", "fine_min": 1, "fine_max": 2, "points": None}
    assert fc(picked=[PICK1, PICK2, extra]) == "wrong_total"


def test_failure_class_refusal_flows_through_provision_checks() -> None:
    assert fc(status="refusal", picked=[]) == "not_picked"
    got = fc(status="refusal", picked=[], candidate_ids={"d#1"})
    assert got == "gold_not_in_candidates"


# --- Candidate and select_config (11.4 selection rule) ---------------------------


def test_candidate_is_frozen() -> None:
    c = Candidate(0.0, 0.01)
    with pytest.raises(AttributeError):
        c.lower = 1.0  # type: ignore[misc]


def test_select_margin_is_strict() -> None:
    res = {"ref": Candidate(None, 0.10), "x": Candidate(-0.05, 0.01)}
    assert select_config(res, "ref") == "ref"
    res["x"] = Candidate(-0.049, 0.01)
    assert select_config(res, "ref") == "x"


def test_select_custom_margin() -> None:
    res = {"ref": Candidate(None, 0.10), "x": Candidate(-0.08, 0.01)}
    assert select_config(res, "ref") == "ref"
    assert select_config(res, "ref", margin=-0.10) == "x"


def test_select_reference_always_acceptable_ignoring_its_lower() -> None:
    res = {"ref": Candidate(-0.9, 0.10)}
    assert select_config(res, "ref") == "ref"


def test_select_cheapest_acceptable_wins() -> None:
    res = {
        "ref": Candidate(None, 0.10),
        "mid": Candidate(0.0, 0.05),
        "cheap": Candidate(-0.01, 0.02),
        "cheapest_bad": Candidate(-0.2, 0.001),
    }
    assert select_config(res, "ref") == "cheap"


def test_select_reference_can_be_cheapest() -> None:
    res = {"ref": Candidate(None, 0.01), "x": Candidate(0.1, 0.05)}
    assert select_config(res, "ref") == "ref"


def test_select_tie_goes_to_reference() -> None:
    res = {"a": Candidate(0.0, 0.05), "ref": Candidate(None, 0.05)}
    assert select_config(res, "ref") == "ref"


def test_select_tie_between_others_goes_to_sorted_name() -> None:
    res = {
        "ref": Candidate(None, 0.10),
        "zeta": Candidate(0.0, 0.02),
        "alpha": Candidate(0.0, 0.02),
    }
    assert select_config(res, "ref") == "alpha"


def test_select_missing_reference_raises() -> None:
    with pytest.raises(ValueError):
        select_config({"x": Candidate(0.0, 0.01)}, "ref")


def test_select_none_lower_for_non_reference_is_not_acceptable() -> None:
    res = {"ref": Candidate(None, 0.10), "x": Candidate(None, 0.01)}
    assert select_config(res, "ref") == "ref"
