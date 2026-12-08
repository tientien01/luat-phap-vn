"""A7 (plan m8-rule-sanction-and-backlog): invalid-citation rate for SPEC §16 Z."""

import math
from datetime import date

from eval.citation_validity import invalid, rate
from eval.schema import Sample
from luatgt.ingest.consolidate import Version

OLD = "100/2019/NĐ-CP#D6.K4.e"  # in force 2020-01-01 .. 2025-01-01
NEW = "168/2024/NĐ-CP#D7.K7.c"  # in force from 2025-01-01
CORPUS = {
    OLD: [Version(OLD, "", "", date(2020, 1, 1), date(2025, 1, 1), None)],
    NEW: [Version(NEW, "", "", date(2025, 1, 1), None, None)],
}


def _sample(day: date, category: str = "B") -> Sample:
    return Sample("X1", "q", day, (), "", category, None, "test", "legal")


def test_in_force_citation_is_valid() -> None:
    answer = "Phạt theo điểm c khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP."
    assert invalid(answer, _sample(date(2025, 6, 1)), CORPUS) == (0, 0, 1)


def test_expired_citation_is_invalid_outside_group_c() -> None:
    answer = "Phạt theo điểm e khoản 4 Điều 6 Nghị định 100/2019/NĐ-CP."
    assert invalid(answer, _sample(date(2025, 6, 1)), CORPUS) == (0, 1, 1)
    # group C compares periods: an older period's provision is a valid citation
    assert invalid(answer, _sample(date(2025, 6, 1), "C"), CORPUS) == (0, 0, 1)


def test_unknown_provision_is_invalid_even_in_group_c() -> None:
    answer = "Phạt theo khoản 9 Điều 99 Nghị định 168/2024/NĐ-CP."
    assert invalid(answer, _sample(date(2025, 6, 1), "C"), CORPUS) == (1, 0, 1)


def test_rate_pools_citations_and_is_nan_without_any() -> None:
    assert rate([(1, 0, 2), (0, 0, 2)]) == 0.25
    assert rate([(0, 1, 2), (0, 0, 2)]) == 0.25
    assert math.isnan(rate([(0, 0, 0)]))
