"""Regression tests for the M6a step 1 review findings."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import pytest

from eval.run_eval import main
from eval.schema import Sample, dump_samples
from luatgt.generation import Passage
from luatgt.generation.citations import REFUSAL
from luatgt.generation.verify import verify
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeChat

if TYPE_CHECKING:
    from collections.abc import Sequence

D100 = "100/2019/NĐ-CP"
D168 = "168/2024/NĐ-CP"
FINE_ID = f"{D100}#D47.K5"
OTHER_ID = f"{D100}#D6.K10"
FINE_800 = "Phạt tiền 800.000 đồng"
FINE_900 = "Phạt tiền 900.000 đồng"
CURRENT = date(2025, 1, 1)


@pytest.mark.parametrize(
    ("answer", "expected_ok"),
    [
        (REFUSAL, True),
        (f"Kết quả tra cứu: {REFUSAL}", True),
        (
            "Kết quả tra cứu: không tìm thấy quy định cụ thể, nhưng mức phạt là 900.000 đồng.",
            False,
        ),
    ],
    ids=["exact-refusal", "prefixed-refusal", "unsupported-fine"],
)
def test_refusal_wording_still_requires_amount_support(
    answer: str, expected_ok: bool
) -> None:
    # Task card criterion 1, M6a backend plan step 1, SPEC §7.2 step 6.
    check = verify(answer, [], set())

    assert check.ok is expected_ok, check.problems
    assert all("trích dẫn" not in problem.casefold() for problem in check.problems)


@pytest.mark.parametrize(
    ("record_clause", "cited_clause", "claim", "expected_ok"),
    [
        ("D7.K4.a", "D7.K13.a", "Phạt 800.000 đồng", False),
        ("D7.K4.a", "D7.K13.a", "Phạt tổ chức 2.000.000 đồng", False),
        ("D7.K4.a", "D7.K13.a", "Trừ 02 điểm giấy phép lái xe", True),
        ("D7.K4.a", "D7.K13", "Tước giấy phép lái xe 01 tháng", True),
        ("D7.K4.a", "D7.K4.a", "Phạt 800.000 đồng", True),
        ("D7.K4.a", "D7.K4", "Phạt 1.000.000 đồng", True),
        ("D7.K4.a", "D7.K4", "Phạt tổ chức 2.000.000 đồng", True),
        ("D7.K4", "D7.K4.a", "Phạt tổ chức 3.000.000 đồng", True),
    ],
    ids=[
        "fine-from-source",
        "org-fine-from-source",
        "points-from-source",
        "months-from-source-ancestor",
        "fine-from-provision",
        "fine-from-provision-ancestor",
        "org-fine-from-provision-ancestor",
        "org-fine-from-provision-descendant",
    ],
)
def test_violation_record_support_depends_on_amount_kind_and_citation(
    record_clause: str, cited_clause: str, claim: str, expected_ok: bool
) -> None:
    # Task card criterion 2, M6a backend plan step 1, SPEC §7.2 step 6.
    provision_id = f"{D168}#{record_clause}"
    source_id = f"{D168}#D7.K13.a"
    cited_id = f"{D168}#{cited_clause}"
    behavior = "Dừng xe, đỗ xe trên cầu"
    context = [Passage(behavior, D168, (cited_id,))]
    record = Violation(
        provision_id=provision_id,
        document_id=D168,
        vehicle_type="motorbike",
        behavior_text=behavior,
        fine_min=800_000,
        fine_max=1_000_000,
        suspension_min_months=1,
        suspension_max_months=3,
        points_deducted=2,
        other_penalties=(),
        source_ids=(source_id,),
        valid_from=CURRENT,
        valid_to=None,
        org_fine_min=2_000_000,
        org_fine_max=3_000_000,
    )

    check = verify(
        f"{claim} [{cited_id}].",
        context,
        {cited_id, provision_id, source_id},
        records=[record],
    )

    assert check.ok is expected_ok, check.problems


@pytest.mark.parametrize(
    ("amount", "expected_ok"),
    [("800.000", True), ("900.000", False)],
    ids=["supported", "unsupported"],
)
def test_line_break_within_sentence_preserves_amount_check(
    amount: str, expected_ok: bool
) -> None:
    # Task card criterion 3, M6a backend plan step 1, SPEC §7.2 step 6.
    answer = f"Phạt {amount}\nđồng [{FINE_ID}]."
    context = [Passage(FINE_800, D100, (FINE_ID,))]

    check = verify(answer, context, {FINE_ID})

    assert check.ok is expected_ok, check.problems


@pytest.mark.parametrize(
    ("answer", "expected_ok"),
    [
        (
            f"Phạt 900.000 đồng tại TP. Hồ Chí Minh [{FINE_ID}]. Xem thêm [{OTHER_ID}].",
            False,
        ),
        (
            f"Phạt 900.000 đồng tại Q. Bình Thạnh [{FINE_ID}]. Xem thêm [{OTHER_ID}].",
            False,
        ),
        (f"**Phạt 900.000 đồng [{FINE_ID}].** Xem thêm [{OTHER_ID}].", False),
        (f"_Phạt 900.000 đồng [{FINE_ID}]!_ Xem thêm [{OTHER_ID}].", False),
        (f"(Phạt 900.000 đồng [{FINE_ID}]?) Xem thêm [{OTHER_ID}].", False),
        (f'"Phạt 900.000 đồng [{FINE_ID}]." Xem thêm [{OTHER_ID}].', False),
        (f"[Phạt 900.000 đồng [{FINE_ID}].] Xem thêm [{OTHER_ID}].", False),
        (f"{FINE_900} [{FINE_ID}]\n\nXem thêm [{OTHER_ID}]", False),
        (f"- Phạt 800.000 đồng [{FINE_ID}]\n- Xem thêm [{OTHER_ID}]", True),
        (f"- Phạt 900.000 đồng [{FINE_ID}]\n- Xem thêm [{OTHER_ID}]", False),
        (f"* Phạt 900.000 đồng [{FINE_ID}]\n* Xem thêm [{OTHER_ID}]", False),
        (f"• Phạt 900.000 đồng [{FINE_ID}]\n• Xem thêm [{OTHER_ID}]", False),
        (f"1. Phạt 900.000 đồng [{FINE_ID}]\n2. Xem thêm [{OTHER_ID}]", False),
        (f"1) Phạt 900.000 đồng [{FINE_ID}]\n2) Xem thêm [{OTHER_ID}]", False),
    ],
    ids=[
        "two-letter-abbreviation",
        "one-letter-abbreviation",
        "bold-period",
        "italic-exclamation",
        "parenthesized-question",
        "quoted-period",
        "bracketed-period",
        "blank-line",
        "supported-list-item",
        "dash-list",
        "asterisk-list",
        "bullet-list",
        "numbered-list-period",
        "numbered-list-parenthesis",
    ],
)
def test_sentence_boundaries_keep_amounts_with_their_own_citations(
    answer: str, expected_ok: bool
) -> None:
    # Task card criterion 4, M6a backend plan step 1, SPEC §7.2 step 6.
    context = [
        Passage(FINE_800, D100, (FINE_ID,)),
        Passage(FINE_900, D100, (OTHER_ID,)),
    ]

    check = verify(answer, context, {FINE_ID, OTHER_ID})

    assert check.ok is expected_ok, check.problems


def test_wrapped_compound_citation_keeps_first_clause_amount_support() -> None:
    # Task card criterion 5, M6a backend plan step 1, SPEC §7.2 step 6.
    first_id = f"{D168}#D7.K9.b"
    second_id = f"{D168}#D7.K12.b"
    context = [
        Passage(FINE_800, D168, (first_id,)),
        Passage("Hình thức xử phạt bổ sung", D168, (second_id,)),
    ]
    answer = (
        f"Theo điểm b khoản 9 và\nđiểm b khoản 12 Điều 7 Nghị định {D168}, "
        "phạt 800.000 đồng."
    )

    check = verify(answer, context, {first_id, second_id})

    assert check.ok, check.problems


class FixedEmbedder:
    name = "fixture-embedder"

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        return np.array([(1.0, 0.0) for _ in texts], dtype=np.float32)


class FixedReranker:
    name = "fixture-reranker"

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        return [0.9] * len(texts)


@pytest.mark.parametrize(
    ("retrieve_args", "expected_exit"),
    [
        ([], 0),
        (
            [
                "--retrieve-with",
                default := __import__(
                    "eval.run_eval", fromlist=["E8_RETRIEVE_WITH"]
                ).E8_RETRIEVE_WITH,
            ],
            0,
        ),
        (["--retrieve-with", "both" if default == "rewritten" else "rewritten"], 1),
    ],
    ids=["implicit-default", "explicit-default", "override"],
)
def test_e8_test_split_requires_default_retrieval(
    retrieve_args: list[str],
    expected_exit: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Task card criterion 6, M6a backend plan step 1, SPEC §11.4.
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GIT_OPTIONAL_LOCKS", "0")
    corpus = Path(__file__).resolve().parent / "fixtures" / "eval" / "consolidated"
    dataset = tmp_path / "questions.jsonl"
    reports = tmp_path / "reports"
    violations = tmp_path / "violations.jsonl"
    pid = f"{D168}#D7.K4.a"
    # step 1b review: E6–E9 now reject an empty violations file
    record = {"provision_id": pid, "document_id": D168, "vehicle_type": "motorbike",
              "behavior_text": "Không giảm tốc độ", "fine_min": 800_000,
              "fine_max": 1_000_000, "suspension_min_months": None,
              "suspension_max_months": None, "points_deducted": None,
              "other_penalties": [], "source_ids": [pid],
              "valid_from": "2025-01-01", "valid_to": None,
              "org_fine_min": None, "org_fine_max": None}  # fmt: skip
    violations.write_text(json.dumps(record) + "\n", encoding="utf-8")
    fine = "Phạt tiền từ 800.000 đồng đến 1.000.000 đồng"
    answer = f"{fine} [{pid}]."
    sample = Sample(
        "m6a-test-a-01",
        "Ngày 12/08/2025, xe máy không giảm tốc độ khi qua nơi đường giao nhau bị phạt bao nhiêu?",
        date(2025, 8, 12),
        (pid,),
        answer,
        "A",
        "motorbike",
        "test",
        "colloquial",
    )
    dump_samples([sample], dataset)
    chunk = Chunk(pid, fine, D168, (pid,), CURRENT, None)
    replies = iter(['{"intent": "rule_question"}'])
    chat = FakeChat(lambda _: next(replies, answer))

    exit_code = main(
        [
            "--config",
            "E8",
            "--split",
            "test",
            "--dataset",
            str(dataset),
            "--corpus",
            str(corpus),
            "--reports",
            str(reports),
            "--violations",
            str(violations),
            *retrieve_args,
        ],
        chat=chat,
        embedder=FixedEmbedder(),
        chunks=[chunk],
        graph={},
        reranker=FixedReranker(),
    )

    if expected_exit == 1:
        report_files = [path for path in reports.rglob("*") if path.is_file()]
        assert (exit_code, len(chat.calls), report_files) == (1, 0, [])
    else:
        assert exit_code == 0, capsys.readouterr().err
        assert chat.calls
        assert list(reports.glob("*/run.json"))
