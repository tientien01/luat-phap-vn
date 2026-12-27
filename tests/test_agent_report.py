"""`eval/agent_report.py`: the pre-registered choice and paired comparisons."""

from typing import Any

import pytest

from eval.agent_report import paired, report

N = 40
GOLD = {f"{g}{i}": [f"{g}-d#{i}"] for g in "CF" for i in range(N)}


def rows(right: int, usd: float) -> dict[str, dict[str, Any]]:
    """`right` of the 40 F questions correct; every C question correct."""
    out: dict[str, dict[str, Any]] = {}
    for q in GOLD:
        ok = float(q[0] == "C" or int(q[1:]) < right)
        metric = "total_fine_accuracy" if q[0] == "F" else "fine_accuracy"
        out[q] = {"category": q[0], "scores": {metric: ok}, "info": {"usd": usd}}
    return out


def test_the_cheapest_config_within_the_margin_wins() -> None:
    agents = {"A41": rows(36, 0.02), "AMINI": rows(36, 0.004), "AHYB": rows(20, 0.001)}
    out = report(agents, rows(0, 0), rows(6, 0), GOLD)
    assert out["chosen"] == "AMINI"  # AHYB is cheaper but 0.4 behind
    assert out["f_vs_e12"]["AMINI"]["diff"] == 0.75
    assert out["f_vs_e12"]["AMINI"]["ci"][0] > 0
    assert out["c_vs_e11"]["AMINI"]["diff"] == 0
    assert out["chosen_vs_e12"]["C"]["fine_accuracy"]["n"] == N


def test_a_cheaper_config_below_the_margin_loses_to_the_reference() -> None:
    agents = {"A41": rows(36, 0.02), "AMINI": rows(30, 0.004)}
    assert report(agents, rows(0, 0), rows(6, 0), GOLD)["chosen"] == "A41"


def test_runs_over_different_questions_are_refused() -> None:
    a = rows(1, 0)
    b = {k: v for k, v in a.items() if k != "F0"}
    with pytest.raises(ValueError, match="same questions"):
        paired(a, b, GOLD, "F", "total_fine_accuracy")
