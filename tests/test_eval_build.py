"""Applying the human review to the drafts (plan M3, step 6)."""

from dataclasses import replace
from datetime import date

# isort: split
from eval.build_dataset import Review, build, parse_review
from eval.schema import Sample

DRAFT = Sample(
    id="A001",
    question="Draft?",
    as_of=date(2026, 12, 2),
    gold_provision_ids=("168/2024/NĐ-CP#D6.K4.b",),
    gold_answer="Phạt tiền từ 800.000 đồng đến 1.000.000 đồng.",
    category="A",
    vehicle_type="car",
    split="dev",
    style="legal",
)
SHEET = """# header

## A001

- Câu hỏi: Draft?
- [ ] giữ  [x] sửa  [ ] bỏ
- Sửa câu hỏi: Fixed?
- Sửa gold: Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng.
- Văn nói: phạt nhiêu?

## A002

- [x] giữ  [ ] sửa  [ ] bỏ

## A003

- [ ] giữ  [ ] sửa  [x] bỏ
- Lý do bỏ: khác chủ thể.
"""


def test_parse_review_reads_decision_and_edits() -> None:
    reviews, problems = parse_review(SHEET)
    assert problems == []
    assert reviews["A001"] == Review(
        "fix",
        question="Fixed?",
        gold="Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng.",
        colloquial="phạt nhiêu?",
    )
    assert reviews["A002"] == Review("keep")
    assert reviews["A003"] == Review("drop")


def test_parse_review_reports_bad_blocks() -> None:
    sheet = "## A001\n- [x] giữ  [x] sửa  [ ] bỏ\n## A002\n- [ ] giữ  [x] sửa  [ ] bỏ\n"
    _, problems = parse_review(sheet)
    assert problems == [
        "A001: 2 boxes ticked, want 1",
        "A002: 'sửa' ticked but no edit line",
    ]


def test_build_applies_edits_colloquial_and_drops() -> None:
    drafts = [DRAFT, replace(DRAFT, id="A002"), replace(DRAFT, id="A003")]
    samples, problems = build(drafts, parse_review(SHEET)[0])
    assert problems == []
    first, second = samples
    # colloquial replaces the (fixed) question; reviewed gold and ids kept
    assert (first.question, first.style) == ("phạt nhiêu?", "colloquial")
    assert first.gold_answer.startswith("Phạt tiền từ 2.000.000")
    assert first.gold_provision_ids == DRAFT.gold_provision_ids
    assert second == replace(DRAFT, id="A002")


def test_build_reports_unreviewed_and_unknown_ids() -> None:
    _, problems = build([DRAFT], {"Z999": Review("keep")})
    assert problems == ["A001: not reviewed", "Z999: reviewed but not drafted"]
