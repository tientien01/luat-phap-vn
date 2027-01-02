"""Acceptance tests for the M10 offline reranker benchmark (`eval/rerank_bench.py`).

Source: docs/plans/completed/m10-small-reranker.md "Step 1. Offline ranking benchmark"
and docs/product/evaluation.md 11.2 and 11.4; Recall@k, MRR and the cluster
bootstrap are those of eval/metrics/retrieval.py and eval/metrics/ci.py.
No models, no network.
"""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from eval.metrics.ci import cluster_paired_bootstrap_diff, provision_clusters
from eval.metrics.retrieval import mrr, recall_at_k

DOC = "168/2024/NĐ-CP"
RED_CAR = f"{DOC}#D6.K9.b"
RED_BIKE = f"{DOC}#D7.K7.c"
HELMET = f"{DOC}#D7.K2.h"
QUERY = "Xe máy vượt đèn đỏ bị phạt bao nhiêu tiền?"
FILLER = "Dừng xe, đỗ xe trên cầu, trong hầm đường bộ không đúng nơi quy định;"
TEXT = {
    RED_CAR: "Điều khiển xe ô tô không chấp hành hiệu lệnh của đèn tín hiệu;",
    RED_BIKE: "Điều khiển xe mô tô không chấp hành hiệu lệnh của đèn tín hiệu;",
    HELMET: "Không đội mũ bảo hiểm cho người đi mô tô, xe máy;",
}


def _case(
    qid: str,
    candidates: Sequence[Sequence[str]],
    gold: Sequence[str],
    path: str = "fast",
    group: str = "A",
    query: str = QUERY,
) -> Any:
    from eval.rerank_bench import Case

    ids = tuple(tuple(c) for c in candidates)
    return Case(
        id=qid,
        group=group,
        style="colloquial",
        path=path,
        query=query,
        texts=tuple(TEXT.get(c[0], FILLER) for c in ids),
        provision_ids=ids,
        gold=tuple(gold),
    )


def _fillers(n: int) -> list[list[str]]:
    return [[f"{DOC}#D6.K3.d{i}"] for i in range(n)]


# --- 1. rerank_order -------------------------------------------------------------


def test_rerank_order_sorts_the_pool_and_keeps_the_rest_in_fused_order() -> None:
    # Criterion 1; plan Step 1 (pool of the served pipeline).
    from eval.rerank_bench import rerank_order

    scores = [0.1, 0.7, 0.3, 0.9, 0.99, 0.95]
    assert rerank_order(6, scores, pool=4) == [3, 1, 2, 0, 4, 5]


def test_rerank_order_breaks_ties_in_fused_order() -> None:
    # Criterion 1.
    from eval.rerank_bench import rerank_order

    assert rerank_order(4, [0.5, 0.8, 0.5, 0.8], pool=4) == [1, 3, 0, 2]


def test_rerank_order_pool_larger_than_the_candidates() -> None:
    # Criterion 1.
    from eval.rerank_bench import rerank_order

    assert rerank_order(3, [0.1, 0.2, 0.3], pool=10) == [2, 1, 0]
    assert rerank_order(0, [], pool=10) == []


def test_rerank_order_without_scores_is_the_fused_order() -> None:
    # Criterion 1; plan Step 2 "No reranker" floor.
    from eval.rerank_bench import rerank_order

    assert rerank_order(4, None, pool=2) == [0, 1, 2, 3]


@pytest.mark.parametrize("scores", [[0.1, 0.2], [0.1, 0.2, 0.3, 0.4]])
def test_rerank_order_rejects_a_wrong_number_of_scores(scores: list[float]) -> None:
    # Criterion 1: one score per candidate.
    from eval.rerank_bench import rerank_order

    with pytest.raises(ValueError):
        rerank_order(3, scores, pool=2)


# --- 2. question_metrics, fast path ----------------------------------------------


def test_question_metrics_fast_path_equals_the_repo_metrics() -> None:
    # Criterion 2; evaluation.md 11.2, eval/metrics/retrieval.py.
    from eval.rerank_bench import question_metrics

    candidates = [*_fillers(3), [RED_BIKE], *_fillers(2), [HELMET, RED_CAR]]
    gold = [RED_BIKE, RED_CAR, f"{DOC}#D7.K9.a"]
    scores = [0.9, 0.8, 0.2, 0.7, 0.6, 0.5, 0.4]
    reranked = [candidates[i] for i in (0, 1, 3, 4, 5, 6, 2)]

    out = question_metrics([_case("q1", candidates, gold)], [scores], pool=30)

    assert set(out) == {"q1"}
    assert out["q1"]["recall@5"] == pytest.approx(recall_at_k(reranked, gold, 5))
    assert out["q1"]["mrr"] == pytest.approx(mrr(reranked, gold))
    assert out["q1"]["hit@1"] == 0.0


@pytest.mark.parametrize(
    "first,hit", [([RED_BIKE], 1.0), ([HELMET, RED_BIKE], 1.0), ([HELMET], 0.0)]
)
def test_question_metrics_hit_at_1_is_any_gold_id_in_the_first_candidate(
    first: list[str], hit: float
) -> None:
    # Criterion 2.
    from eval.rerank_bench import question_metrics

    case = _case("q1", [first, [RED_CAR]], [RED_BIKE, RED_CAR])

    assert question_metrics([case], None, pool=10)["q1"]["hit@1"] == hit


def test_question_metrics_leaves_out_questions_with_no_gold() -> None:
    # Criterion 2: group E has no gold.
    from eval.rerank_bench import question_metrics

    cases = [
        _case("q1", [[RED_BIKE]], [RED_BIKE]),
        _case("e1", [[HELMET]], [], group="E", query="Thủ tục đổi hộ chiếu?"),
    ]

    assert set(question_metrics(cases, [[0.9], [0.1]], pool=10)) == {"q1"}


def test_question_metrics_scores_zero_when_there_are_no_candidates() -> None:
    # Criterion 2: never skipped.
    from eval.rerank_bench import question_metrics

    cases = [_case("q1", [], [RED_BIKE])]
    zero = {"recall@5": 0.0, "mrr": 0.0, "hit@1": 0.0}

    assert question_metrics(cases, None, pool=10) == {"q1": zero}
    assert question_metrics(cases, [[]], pool=10) == {"q1": zero}


# --- 3. question_metrics, several cases per id -----------------------------------


def test_question_metrics_agent_path_combines_the_cases_of_an_id() -> None:
    # Criterion 3; plan Step 1 "For the agent".
    from eval.rerank_bench import question_metrics

    gold = [RED_BIKE, HELMET]
    cases = [
        _case("f1", [[RED_BIKE], *_fillers(2)], gold, path="agent", group="F"),
        _case("f1", [*_fillers(1), [HELMET]], gold, path="agent", group="F"),
    ]

    out = question_metrics(cases, None, pool=10)

    assert set(out) == {"f1"}
    assert out["f1"]["recall@5"] == pytest.approx(1.0)
    assert out["f1"]["hit@1"] == pytest.approx(0.5)
    assert out["f1"]["mrr"] == pytest.approx((1.0 + 0.5) / 2)


def test_question_metrics_agent_recall_counts_a_gold_id_once() -> None:
    # Criterion 3: share of the gold ids, not of the cases; an empty case is 0.
    from eval.rerank_bench import question_metrics

    gold = [RED_BIKE, HELMET]
    cases = [
        _case("f1", [[RED_BIKE]], gold, path="agent", group="F"),
        _case("f1", [[RED_BIKE]], gold, path="agent", group="F"),
        _case("f1", [], gold, path="agent", group="F"),
    ]

    out = question_metrics(cases, [[0.9], [0.8], []], pool=10)["f1"]

    assert out["recall@5"] == pytest.approx(0.5)
    assert out["hit@1"] == pytest.approx(2 / 3)
    assert out["mrr"] == pytest.approx(2 / 3)


# --- 4. the metric can see a difference ------------------------------------------


def test_question_metrics_perfect_scorer_beats_the_reversed_scorer() -> None:
    # Criterion 4; plan Step 1 (compare any reranker against bge).
    from eval.rerank_bench import question_metrics

    case = _case("q1", [*_fillers(8), [RED_BIKE]], [RED_BIKE])
    perfect = [0.0] * 8 + [1.0]
    reverse = [1.0 - s for s in perfect]

    good = question_metrics([case], [perfect], pool=10)["q1"]
    bad = question_metrics([case], [reverse], pool=10)["q1"]

    assert good == {"recall@5": 1.0, "mrr": 1.0, "hit@1": 1.0}
    assert bad["recall@5"] == 0.0
    assert bad["mrr"] == pytest.approx(1 / 9)
    assert bad["hit@1"] == 0.0


def test_question_metrics_larger_pool_brings_in_the_11th_candidate() -> None:
    # Criterion 4; plan Step 2 (pools 10, 20 and 30).
    from eval.rerank_bench import question_metrics

    case = _case("q1", [*_fillers(10), [RED_BIKE], *_fillers(1)], [RED_BIKE])
    scores = [[0.1] * 10 + [0.9, 0.1]]

    small = question_metrics([case], scores, pool=10)["q1"]
    large = question_metrics([case], scores, pool=20)["q1"]

    assert small["recall@5"] == 0.0
    assert small["mrr"] == pytest.approx(1 / 11)
    assert large == {"recall@5": 1.0, "mrr": 1.0, "hit@1": 1.0}


# --- 5. auc ----------------------------------------------------------------------


@pytest.mark.parametrize(
    "answerable,refused,expected",
    [
        ([0.9, 0.8], [0.2, 0.1], 1.0),
        ([0.1, 0.2], [0.8, 0.9], 0.0),
        ([0.5, 0.5], [0.5], 0.5),
        ([0.9, 0.4], [0.4, 0.6], 0.625),  # pairs: 1, 1, 0.5, 0
        ([0.7], [0.1, 0.8, 0.2], 2 / 3),
    ],
)
def test_auc_is_the_probability_an_answerable_score_is_higher(
    answerable: list[float], refused: list[float], expected: float
) -> None:
    # Criterion 5; plan Step 1 "For refusals".
    from eval.rerank_bench import auc

    assert auc(answerable, refused) == pytest.approx(expected)


@pytest.mark.parametrize("answerable,refused", [([], [0.1]), ([0.9], []), ([], [])])
def test_auc_is_none_when_a_side_is_empty(
    answerable: list[float], refused: list[float]
) -> None:
    # Criterion 5.
    from eval.rerank_bench import auc

    assert auc(answerable, refused) is None


# --- 6. compare ------------------------------------------------------------------

IDS = [f"q{i:02d}" for i in range(12)]
# Three questions share each gold provision, so the clusters matter.
GOLD = {q: [f"{DOC}#D7.K{i // 3}.a"] for i, q in enumerate(IDS)}
RUN = dict(zip(IDS, [1, 1, 1, 1, 1, 0.5, 0, 0, 0, 1, 0, 1], strict=True))
REF = dict(zip(IDS, [0, 0, 0, 1, 1, 0.5, 1, 0, 0, 1, 0, 0], strict=True))


def test_compare_is_the_cluster_bootstrap_of_run_minus_ref() -> None:
    # Criterion 6; evaluation.md 11.4 "Questions sharing a source".
    from eval.rerank_bench import compare

    cluster = provision_clusters(GOLD.items())
    expected = cluster_paired_bootstrap_diff(
        [RUN[q] for q in IDS], [REF[q] for q in IDS], [cluster[q] for q in IDS]
    )

    out = compare(RUN, REF, GOLD)

    assert out == pytest.approx(expected)
    assert out[0] == pytest.approx(sum(RUN[q] - REF[q] for q in IDS) / len(IDS))
    assert out[1] < out[0] < out[2]


def test_compare_does_not_depend_on_dict_insertion_order() -> None:
    # Criterion 6.
    from eval.rerank_bench import compare

    run = {q: RUN[q] for q in reversed(IDS)}
    ref = {q: REF[q] for q in IDS[5:] + IDS[:5]}
    gold = {q: GOLD[q] for q in IDS[1::2] + IDS[::2]}

    assert compare(run, ref, gold) == compare(RUN, REF, GOLD)


@pytest.mark.parametrize(
    "ref",
    [
        {q: v for q, v in REF.items() if q != "q00"},
        {**REF, "q99": 1.0},
        {("q99" if q == "q00" else q): v for q, v in REF.items()},
    ],
)
def test_compare_rejects_different_question_sets(ref: dict[str, float]) -> None:
    # Criterion 6.
    from eval.rerank_bench import compare

    with pytest.raises(ValueError):
        compare(RUN, ref, {**GOLD, "q99": [HELMET]})


# --- 7. JSONL round trip ---------------------------------------------------------


def test_write_then_load_cases_is_an_exact_round_trip(tmp_path: Path) -> None:
    # Criterion 7; plan Step 1 "Save ... the candidates and the text".
    from eval.rerank_bench import Case, load_cases, write_cases

    cases = [
        Case(
            id="q1",
            group="B",
            style="colloquial",
            path="fast",
            query="Uống bia lái xe máy bị phạt sao?",
            texts=("Điều 7.\u2028Khoản 7:\nphạt tiền từ 4.000.000 đồng", TEXT[HELMET]),
            provision_ids=((RED_BIKE, f"{DOC}#D7.K7"), (HELMET,)),
            gold=(RED_BIKE,),
        ),
        _case("e1", [], [], path="agent", group="E"),
    ]
    path = tmp_path / "cases.jsonl"

    write_cases(path, cases)
    loaded = load_cases(path)

    assert loaded == cases
    assert loaded[1].texts == () and loaded[1].provision_ids == ()
    lines = path.read_bytes().decode("utf-8").rstrip("\n").split("\n")
    assert len(lines) == len(cases)
    assert [json.loads(line)["id"] for line in lines] == ["q1", "e1"]
