"""M10 step 6: which test runs may be compared (findings of the Codex skeptic)."""

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from eval import run_agent_eval
from eval.rerank_choice import SAME, check_runs, choose
from luatgt.agent.tools import INTERNAL_ERROR

NAMES = ("bge", "lupe", "distill-2")
THRESHOLDS = {"bge": 0.5, "lupe": 0.9, "distill-2": 0.6}
TIMED = {n: f"{n}@weights" for n in NAMES}


def records() -> dict[str, dict[str, Any]]:
    return {
        n: dict.fromkeys(SAME, "same")
        | {
            "config": "A41" if n == "bge" else f"A41-{n}",
            "split": "test",
            "dirty": False,
            "reranker": TIMED[n],
            "refuse_below": THRESHOLDS[n],
            "unlike_below": THRESHOLDS[n],
        }
        for n in NAMES
    }


ROWS: dict[str, Any] = {n: {"A1": {}, "F1": {}} for n in NAMES}


def test_runs_that_differ_only_in_the_reranker_are_accepted() -> None:
    check_runs(records(), ROWS, {"A1", "F1"}, TIMED)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("split", "dev"),
        ("dirty", True),
        ("driver", "another-model"),
        ("chat_model", "another-model"),
        ("commit", "another"),
        ("corpus_sha256", "another"),
        ("violations_sha256", "another"),
        ("onnx", "fp32"),
        ("refuse_below", 0.5),
        ("unlike_below", 0.5),
        ("reranker", "lupe@other-weights"),
    ],
)
def test_any_other_difference_is_refused(key: str, value: object) -> None:
    runs = records()
    runs["lupe"][key] = value
    with pytest.raises(ValueError, match=f"lupe: {key}"):
        check_runs(runs, ROWS, {"A1", "F1"}, TIMED)


def test_the_same_question_missing_from_every_run_is_refused() -> None:
    with pytest.raises(ValueError, match="test split"):
        check_runs(records(), ROWS, {"A1", "F1", "F2"}, TIMED)


def test_an_unscored_refusal_gives_no_verdict() -> None:
    def rows() -> dict[str, Any]:
        cells = {"A1": "fine_accuracy", "F1": "total_fine_accuracy"}
        cells |= {"E1": "refusal_correct", "E2": "refusal_correct"}
        return {
            q: {"category": q[0], "scores": {m: 1.0}, "info": {}}
            for q, m in cells.items()
        }

    runs = {n: rows() for n in NAMES}
    gold = {q: [q] for q in runs["bge"]}
    ratios = {"lupe": 0.3, "distill-2": 0.3}
    assert choose(runs, gold, ratios)["chosen"] == "lupe"
    runs["lupe"]["E2"]["scores"]["refusal_correct"] = None
    with pytest.raises(ValueError, match="group E"):
        choose(runs, gold, ratios)


def test_a_broken_tool_is_an_infra_error_even_when_the_agent_answers() -> None:
    def result(content: str) -> Any:
        message = {"role": "tool", "content": content}
        return SimpleNamespace(fallback_reason=None, messages=[message])

    hint = f'{{"status":"error","hint":"{INTERNAL_ERROR}"}}'
    assert run_agent_eval._infra_error(result(hint)) == "tool_error"
    bad_argument = '{"status":"error","hint":"as_of: invalid date"}'
    assert run_agent_eval._infra_error(result(bad_argument)) is None


def test_a_finalist_cannot_be_rerun_on_test(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    argv = ["--config", "A41", "--split", "test", "--reranker", "distill-2"]
    argv += ["--allow-test-rerun", "--reports", str(tmp_path)]
    assert run_agent_eval.main(argv) == 1
    assert "once" in capsys.readouterr().err


def test_a_finalist_runs_with_int8_models_only(
    capsys: pytest.CaptureFixture[str],
) -> None:
    argv = ["--config", "A41", "--split", "dev", "--reranker", "lupe"]
    assert run_agent_eval.main([*argv, "--onnx", "fp32"]) == 1
    assert "int8 only" in capsys.readouterr().err


def test_the_served_mix_never_runs_on_test(
    capsys: pytest.CaptureFixture[str],
) -> None:
    argv = ["--config", "A41", "--split", "test", "--reranker", "served"]
    assert run_agent_eval.main(argv) == 1
    assert "dev only" in capsys.readouterr().err


def test_the_served_mix_uses_the_thresholds_the_api_serves() -> None:
    from luatgt.agent import guard
    from luatgt.api import main as api

    served = run_agent_eval.CANDIDATE_THRESHOLDS[run_agent_eval.SERVED]
    assert served == (api.REFUSE_BELOW, guard.UNLIKE_BELOW)
