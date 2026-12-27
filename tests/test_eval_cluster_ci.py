"""Cluster bootstrap and provision clusters for the step 6 comparisons.

Source: docs/plans/completed/m9a-agent-mcp.md "Step 6 detail" (Design: bootstrap
unit = clusters of shared gold provisions; Interface, `eval/metrics/ci.py`) and
docs/product/evaluation.md 11.4. Pure functions: no LLM, no network.
"""

from statistics import mean

import pytest

from eval.metrics.ci import (
    cluster_paired_bootstrap_diff,
    paired_bootstrap_diff,
    provision_clusters,
)

# --- provision_clusters ----------------------------------------------------------


def test_clusters_share_a_gold_provision() -> None:
    out = provision_clusters([("q1", ["p1", "p2"]), ("q2", ["p2"]), ("q3", ["p9"])])
    assert out["q1"] == out["q2"]
    assert out["q3"] != out["q1"]


def test_clusters_are_transitive() -> None:
    out = provision_clusters(
        [("a", ["p1"]), ("b", ["p1", "p2"]), ("c", ["p2", "p3"]), ("d", ["p3"])]
    )
    assert len({out[q] for q in "abcd"}) == 1


def test_question_without_gold_ids_is_its_own_cluster() -> None:
    out = provision_clusters([("a", []), ("b", []), ("c", ["p1"])])
    assert len(set(out.values())) == 3


def test_clusters_numbered_by_first_member_in_sorted_id_order() -> None:
    samples = [("d", ["p2"]), ("c", ["p1"]), ("b", ["p2"]), ("a", ["p3"])]
    out = provision_clusters(samples)
    # sorted ids: a (p3) -> 0, b (p2, with d) -> 1, c (p1) -> 2
    assert out == {"a": 0, "b": 1, "d": 1, "c": 2}


def test_clusters_accept_any_iterable() -> None:
    out = provision_clusters(iter([("a", ("p1",)), ("b", ("p1",))]))
    assert out == {"a": 0, "b": 0}


# --- cluster_paired_bootstrap_diff -----------------------------------------------

A = [1.0, 0.0, 1.0, 1.0, 0.0, 1.0]
B = [0.0, 0.0, 1.0, 0.0, 0.0, 1.0]
CL = [0, 0, 1, 1, 2, 2]


def test_cluster_point_is_mean_difference() -> None:
    point, low, high = cluster_paired_bootstrap_diff(A, B, CL)
    assert point == pytest.approx(mean(A) - mean(B))
    assert low <= point <= high


def test_cluster_same_seed_same_result() -> None:
    first = cluster_paired_bootstrap_diff(A, B, CL, seed=5)
    assert first == cluster_paired_bootstrap_diff(A, B, CL, seed=5)


def test_cluster_one_cluster_gives_zero_width() -> None:
    point, low, high = cluster_paired_bootstrap_diff(A, B, [7] * 6)
    assert low == high == pytest.approx(point)


def test_cluster_accepts_hashable_labels() -> None:
    labels = ["x", "x", "y", "y", ("z", 1), ("z", 1)]
    point, low, high = cluster_paired_bootstrap_diff(A, B, labels)
    assert low <= point <= high


@pytest.mark.parametrize(
    "a,b,clusters",
    [
        ([1.0, 0.0], [1.0], [0, 0]),  # unequal lengths
        ([], [], []),  # empty
        ([1.0, 0.0], [1.0, 0.0], [0]),  # clusters length mismatch
    ],
)
def test_cluster_bad_input_raises(
    a: list[float], b: list[float], clusters: list[int]
) -> None:
    with pytest.raises(ValueError):
        cluster_paired_bootstrap_diff(a, b, clusters)


def test_cluster_ci_wider_when_items_in_a_cluster_agree() -> None:
    # 10 clusters of 10 items; every item of a cluster has the same difference
    # (1 for five clusters, 0 for five), so the items are fully correlated.
    # Per-item SE of the mean ~ 0.05; per-cluster SE ~ 0.16.
    a: list[float] = []
    b: list[float] = []
    clusters: list[int] = []
    for c in range(10):
        a += [float(c % 2)] * 10
        b += [0.0] * 10
        clusters += [c] * 10
    point, low, high = cluster_paired_bootstrap_diff(
        a, b, clusters, n_resamples=1000, seed=0
    )
    _, item_low, item_high = paired_bootstrap_diff(a, b, n_resamples=1000, seed=0)
    assert point == pytest.approx(0.5)
    assert high - low >= item_high - item_low
    assert high - low > 2 * (item_high - item_low)
