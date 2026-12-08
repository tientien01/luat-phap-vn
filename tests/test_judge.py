"""A3 judge helpers. Sources: docs/product/evaluation.md §11.4 (judge calibrated
against ~30 human-graded samples, agreement reported) and §11.5 (G-Eval criterion 1:
the answer states the as_of date applied); plan step A3 (bar >= 80% agreement, kappa)."""

import datetime

import pytest

from eval.judge import agreement, calibration_sample, states_as_of

D = datetime.date(2024, 1, 5)


@pytest.mark.parametrize(
    "answer",
    [
        "Tính đến 05/01/2024, mức phạt là 4 triệu.",
        "Tại ngày 5/1/2024 mức phạt là 4 triệu.",
        "Theo quy định ngày 05 tháng 01 năm 2024 thì phạt 4 triệu.",
        "Vào ngày 5 tháng 1 năm 2024 thì phạt 4 triệu.",
    ],
)
def test_states_as_of_true_for_each_format(answer: str) -> None:
    # §11.5 criterion 1: answer states the as_of date, in any accepted format.
    assert states_as_of(answer, D) is True


@pytest.mark.parametrize(
    "answer",
    [
        "Tính đến 06/01/2024, mức phạt là 4 triệu.",
        "Ngày 5 tháng 1 năm 2023 mức phạt là 4 triệu.",
        "Mức phạt là 4 triệu đồng.",
    ],
)
def test_states_as_of_false_for_other_or_no_date(answer: str) -> None:
    # §11.5 criterion 1: a different date or no date does not count.
    assert states_as_of(answer, D) is False


def _rows() -> list[dict]:
    sizes = {"A": 20, "B": 15, "C": 10, "D": 5, "E": 2}
    return [{"id": f"{g}{i}", "group": g} for g, k in sizes.items() for i in range(k)]


def test_sample_size_and_unique_ids() -> None:
    # §11.4 ~30 human-graded samples: n rows, no duplicates.
    out = calibration_sample(_rows(), 30, seed=1)
    ids = [r["id"] for r in out]
    assert len(out) == 30 and len(set(ids)) == 30


def test_sample_deterministic_for_seed() -> None:
    # §11.4: reproducible calibration set.
    assert calibration_sample(_rows(), 30, seed=3) == calibration_sample(
        _rows(), 30, seed=3
    )


def test_sample_covers_every_group() -> None:
    # §11.4: every group (A-E) appears when n >= number of groups, even a tiny one.
    for seed in range(5):
        out = calibration_sample(_rows(), 5, seed=seed)
        assert {r["group"] for r in out} == set("ABCDE")


def test_sample_n_larger_than_rows_returns_all() -> None:
    rows = _rows()
    out = calibration_sample(rows, 1000)
    assert sorted(r["id"] for r in out) == sorted(r["id"] for r in rows)


def test_agreement_perfect() -> None:
    # Plan A3: kappa of perfect agreement is 1.0.
    assert agreement([True, False, True, False], [True, False, True, False]) == (
        1.0,
        1.0,
    )


def test_agreement_hand_computed_kappa() -> None:
    # 10 pairs: both T 5, judge T/human F 1, judge F/human T 1, both F 3.
    # observed = (5+3)/10 = 0.8; judge T = 6/10, human T = 6/10
    # expected = 0.6*0.6 + 0.4*0.4 = 0.52; kappa = (0.8-0.52)/(1-0.52) = 0.58333...
    judge = [True] * 6 + [False] * 4
    human = [True] * 5 + [False] + [True] + [False] * 3
    obs, kappa = agreement(judge, human)
    assert obs == pytest.approx(0.8)
    assert kappa == pytest.approx(0.28 / 0.48)


def test_agreement_single_label_everywhere_is_kappa_one() -> None:
    # Expected agreement 1 and observed 1 -> kappa defined as 1.0 (no 0/0).
    assert agreement([True] * 4, [True] * 4) == (1.0, 1.0)


def test_agreement_rejects_bad_input() -> None:
    with pytest.raises(ValueError):
        agreement([True], [True, False])
    with pytest.raises(ValueError):
        agreement([], [])
