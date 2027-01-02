"""M10 step 6, choosing a reranker from paired test runs."""

from importlib.util import find_spec
from typing import Any

import pytest

GOLD = {f"{g}{i}": [f"{g}-d#{i}"] for g in "ABCDEF" for i in range(10)}
RATIOS = {"lupe": 0.5, "distill-2": 0.5}
Rows = dict[str, dict[str, Any]]


def rows(fine: int = 8, total: int = 8, refusal: int = 9, gold=GOLD) -> Rows:
    out = {}
    for q in gold:
        g, i = q[0], int(q[1:])
        scores = {
            "fine_accuracy": float(i < fine) if g in "ABC" else None,
            "total_fine_accuracy": float(i < total) if g == "F" else None,
            "refusal_correct": float(i < refusal) if g == "E" else None,
        }
        out[q] = {"category": g, "scores": scores, "info": {}}
    return out


@pytest.fixture
def runs() -> dict[str, Rows]:
    return {name: rows() for name in ("bge", "lupe", "distill-2")}


def choose(runs, gold=GOLD, ratios=RATIOS):
    assert find_spec("eval.rerank_choice"), "Missing eval/rerank_choice.py"
    from eval import rerank_choice

    return rerank_choice.choose(runs, gold, ratios)


@pytest.mark.parametrize("failed", ["fine", "total", "refusal", "time"])
def test_each_failed_check_alone_disqualifies_a_finalist(runs, failed):
    # M10 step 6 rules 1–4 and card rule 4, only the other finalist passes.
    ratios = RATIOS.copy()
    if failed == "time":
        ratios["lupe"] = 0.501
    else:
        runs["lupe"] = rows(**{failed: 8 if failed == "refusal" else 0})
    result = choose(runs, ratios=ratios)
    lupe = result["candidates"]["lupe"]
    assert lupe["checks"] == {
        k: k != failed for k in ("fine", "total", "refusal", "time")
    }
    assert lupe["passes"] is False
    assert result["chosen"] == "distill-2"


def test_refusal_and_time_boundaries_pass_and_tie_goes_to_lupe(runs):
    # M10 step 6 rules 2–4 and task card tie rule.
    result = choose(runs)
    assert result["chosen"] == "lupe"
    for name in RATIOS:
        candidate = result["candidates"][name]
        assert candidate["refusal"] == pytest.approx(0.9)
        assert candidate["time_ratio"] == 0.5
        assert candidate["checks"] == {
            "fine": True,
            "total": True,
            "refusal": True,
            "time": True,
        }
        assert candidate["passes"] is True


@pytest.mark.parametrize("winner", ["lupe", "distill-2"])
def test_more_right_answers_wins_when_both_pass(runs, winner):
    # M10 step 6 rule 4 and card scoring contract, A–C pooled plus F totals.
    runs[winner] = rows(fine=9, total=10)
    result = choose(runs)
    assert result["chosen"] == winner
    candidate = result["candidates"][winner]
    assert candidate["right"] == 37
    for key, n, score in [("fine", 30, 0.9), ("total", 10, 1.0)]:
        paired = candidate[key]
        assert paired["n"] == n
        assert paired["base"] == pytest.approx(0.8)
        assert paired["run"] == pytest.approx(score)
        assert paired["diff"] == pytest.approx(score - 0.8)
        low, high = paired["ci"]
        assert -0.05 < low <= high


def test_d_and_f_fine_scores_never_count(runs):
    # Card exclusions for M10 step 6 rule 1.
    for q in GOLD:
        if q[0] in "DF":
            runs["distill-2"][q]["scores"]["fine_accuracy"] = 1.0
            runs["bge"][q]["scores"]["fine_accuracy"] = 0.0
    result = choose(runs)
    trained = result["candidates"]["distill-2"]
    assert trained["fine"]["n"] == 30
    assert trained["fine"]["diff"] == 0
    assert trained["right"] == 32
    assert result["chosen"] == "lupe"


def test_neither_passes_keeps_bge(runs):
    # M10 step 6 rule 4.
    runs["lupe"] = rows(total=0)
    runs["distill-2"] = rows(fine=0)
    assert choose(runs)["chosen"] == "bge"


def test_exact_five_point_loss_fails_both_strict_margins():
    # M10 step 6 rule 1 and evaluation §11.4, one loss per 20-question cluster.
    gold = {f"{g}{i}": [f"{g}-d#{i // 20}"] for g in "ABCF" for i in range(40)}
    gold.update({q: ids for q, ids in GOLD.items() if q[0] in "DE"})
    runs = {name: rows(0, 0, gold=gold) for name in ("bge", "lupe", "distill-2")}
    for g in "ABCF":
        metric = "total_fine_accuracy" if g == "F" else "fine_accuracy"
        for i in (0, 20):
            runs["bge"][f"{g}{i}"]["scores"][metric] = 1.0
    checks = choose(runs, gold)["candidates"]["lupe"]["checks"]
    assert checks["fine"] is False
    assert checks["total"] is False


def test_shared_provisions_determine_the_lower_bound(runs):
    # Evaluation §11.4 and M10 step 6 rule 1, two clusters with opposite outcomes.
    gold = GOLD.copy()
    for i in range(10):
        gold[f"F{i}"] = [f"clause#{i // 5}"]
        runs["bge"][f"F{i}"]["scores"]["total_fine_accuracy"] = float(i >= 5)
        runs["distill-2"][f"F{i}"]["scores"]["total_fine_accuracy"] = float(i < 5)
    trained = choose(runs, gold)["candidates"]["distill-2"]
    assert trained["total"]["diff"] == 0
    assert trained["total"]["ci"][0] < -0.8
    assert trained["checks"]["total"] is False
    assert trained["passes"] is False


def test_different_question_sets_are_rejected(runs):
    # Evaluation §11.4 paired questions and card validation.
    del runs["lupe"]["A0"]
    with pytest.raises(ValueError):
        choose(runs)


def test_missing_reference_is_rejected(runs):
    # Card validation for M10 step 6 reference.
    del runs["bge"]
    with pytest.raises(ValueError):
        choose(runs)


@pytest.mark.parametrize("missing", RATIOS)
def test_missing_time_ratio_is_rejected(runs, missing):
    # Card validation for M10 step 6 rule 3.
    ratios = RATIOS.copy()
    del ratios[missing]
    with pytest.raises(ValueError):
        choose(runs, ratios=ratios)


@pytest.mark.parametrize("name", ["bge", "lupe", "distill-2"])
def test_infra_error_names_run_and_question(runs, name):
    # Card validation, a failed trial must be rerun.
    runs[name]["C7"]["info"]["infra_error"] = "timeout"
    with pytest.raises(ValueError) as error:
        choose(runs)
    assert name in str(error.value) and "C7" in str(error.value)
