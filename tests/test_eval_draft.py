"""Eval drafting tests (plan M3, step 5): gold comes from the corpus, never the LLM."""

import json
from datetime import date
from pathlib import Path

import pytest

# isort: split
from eval.draft import (
    deferred_targets,
    draft,
    load_provisions,
    main,
    touched,
    vehicle_type,
)
from eval.metrics.answer import REFUSAL
from eval.metrics.numbers import parse_amounts
from eval.schema import load_samples
from eval.validate_dataset import load_corpus, validate

# isort: split
from luatgt.llm import FakeChat

CURRENT = date(2026, 12, 2)
D100, D168, D238, L36 = (
    "100/2019/NĐ-CP",
    "168/2024/NĐ-CP",
    "238/2026/NĐ-CP",
    "36/2024/QH15",
)
CAR = "Xử phạt người điều khiển xe ô tô vi phạm quy tắc giao thông đường bộ"
BELT = "Không thắt dây an toàn khi điều khiển xe chạy trên đường"
BRIDGE = "Dừng xe, đỗ xe trên cầu"
PAIRS = {f"{D100}#D5.K3.b": f"{D168}#D6.K4.b", f"{D100}#D5.K3.c": f"{D168}#D6.K4.c"}
COUNTS = {"A": 1, "B": 1, "C": 1, "D": 1, "E": 2}

# (id, doc, article, clause, point, heading, text, valid_from, valid_to)
ROWS = [
    (f"{D100}#D5", D100, "5", None, None, CAR, "", "2020-01-01", "2025-01-01"),
    (
        f"{D100}#D5.K3",
        D100,
        "5",
        "3",
        None,
        "",
        (
            "Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với người điều khiển xe "
            "thực hiện một trong các hành vi vi phạm sau đây:"
        ),
        "2020-01-01",
        "2025-01-01",
    ),
    (
        f"{D100}#D5.K3.b",
        D100,
        "5",
        "3",
        "b",
        "",
        BELT + ";",
        "2020-01-01",
        "2025-01-01",
    ),
    (
        f"{D100}#D5.K3.c",
        D100,
        "5",
        "3",
        "c",
        "",
        BRIDGE + ";",
        "2020-01-01",
        "2025-01-01",
    ),
    (f"{D168}#D6", D168, "6", None, None, CAR, "", "2025-01-01", None),
    (
        f"{D168}#D6.K3",
        D168,
        "6",
        "3",
        None,
        "",
        (
            "Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với người điều khiển xe "
            "thực hiện một trong các hành vi vi phạm sau đây:"
        ),
        "2025-01-01",
        None,
    ),
    (
        f"{D168}#D6.K3.m",
        D168,
        "6",
        "3",
        "m",
        "",
        "Chở trẻ em dưới 10 tuổi ngồi cùng hàng ghế với người lái xe;",
        "2025-01-01",
        None,
    ),
    (
        f"{D168}#D6.K4",
        D168,
        "6",
        "4",
        None,
        "",
        (
            "Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng đối với người điều khiển xe "
            "thực hiện một trong các hành vi vi phạm sau đây:"
        ),
        "2025-01-01",
        None,
    ),
    (f"{D168}#D6.K4.b", D168, "6", "4", "b", "", BELT + ";", "2025-01-01", None),
    (f"{D168}#D6.K4.c", D168, "6", "4", "c", "", BRIDGE + ";", "2025-01-01", None),
    (
        f"{D238}#D2",
        D238,
        "2",
        None,
        None,
        "Sửa đổi, bổ sung một số điểm, khoản của Điều 6",
        "",
        "2026-08-15",
        None,
    ),
    (
        f"{D238}#D2.K1",
        D238,
        "2",
        "1",
        None,
        "",
        (
            'Sửa đổi, bổ sung điểm m khoản 3 như sau: "m) Chở trẻ em trên xe, trừ '
            'trường hợp quy định tại khoản 4 Điều 7;"'
        ),
        "2026-08-15",
        None,
    ),
    (
        f"{D238}#D20",
        D238,
        "20",
        None,
        None,
        "Hiệu lực thi hành",
        "",
        "2026-08-15",
        None,
    ),
    (
        f"{D238}#D20.K1",
        D238,
        "20",
        "1",
        None,
        "",
        "Nghị định này có hiệu lực từ ngày 15 tháng 8 năm 2026, bổ sung khoản 2 Điều 9.",
        "2026-08-15",
        None,
    ),
    (f"{L36}#D10", L36, "10", None, None, "Quy tắc chung", "", "2025-01-01", None),
    (
        f"{L36}#D10.K2",
        L36,
        "10",
        "2",
        None,
        "",
        (
            "Người lái xe, người được chở trên xe ô tô phải thắt dây đai an toàn tại "
            "những chỗ có trang bị dây đai an toàn khi xe đang chạy."
        ),
        "2025-01-01",
        None,
    ),
]


def _corpus(tmp_path: Path) -> Path:
    folder = tmp_path / "consolidated"
    folder.mkdir()
    docs: dict[str, dict[str, list[dict[str, object]]]] = {}
    for pid, doc, art, cl, pt, head, text, start, end in ROWS:
        d = docs.setdefault(doc, {"provisions": [], "versions": []})
        parent = f"{doc}#D{art}" + (f".K{cl}" if pt else "") if cl else None
        d["provisions"].append(
            {
                "id": pid,
                "document_id": doc,
                "article": art,
                "clause": cl,
                "point": pt,
                "parent_id": parent,
                "heading": head,
                "text": text,
            }
        )
        d["versions"].append(
            {
                "provision_id": pid,
                "heading": head,
                "content": text or head,
                "valid_from": start,
                "valid_to": end,
                "amended_by": None,
            }
        )
    for doc, d in docs.items():
        payload = {"document_id": doc, **d, "problems": []}
        name = doc.replace("/", "-").replace("Đ", "D") + ".json"
        (folder / name).write_text(
            json.dumps(payload, ensure_ascii=False), encoding="utf-8"
        )
    return folder


def _reply(messages: list[dict[str, str]]) -> str:
    return '"Phạt bao nhiêu, 999.000 đồng à?"\n'  # numbers in the LLM reply


def test_vehicle_type_reads_mo_to_before_o_to() -> None:
    assert vehicle_type("người điều khiển xe mô tô, xe gắn máy") == "motorbike"
    assert vehicle_type(CAR) == "car"
    assert vehicle_type("Xử phạt cơ sở đào tạo lái xe") is None


def test_touched_covers_target_its_children_and_its_parents() -> None:
    targets = {f"{D168}#D6.K3"}
    assert touched(f"{D168}#D6.K3", targets)
    assert touched(f"{D168}#D6.K3.m", targets)
    assert touched(f"{D168}#D6", targets)
    assert not touched(f"{D168}#D6.K4.b", targets)
    assert not touched(f"{D168}#D6.K30", targets)


def test_deferred_targets_skip_quoted_text_and_effect_articles(tmp_path: Path) -> None:
    hits = deferred_targets(load_provisions(_corpus(tmp_path)))[D168]
    assert f"{D168}#D6.K3.m" in hits  # article from the heading "của Điều 6"
    assert f"{D168}#D7.K4" not in hits  # inside the quoted new text
    assert f"{D168}#D9.K2" not in hits  # "Hiệu lực thi hành" amends nothing


def test_draft_takes_gold_from_corpus_not_llm(tmp_path: Path) -> None:
    folder = _corpus(tmp_path)
    corpus = load_corpus(folder)
    drafts, problems = draft(
        load_provisions(folder), corpus, CURRENT, FakeChat(_reply), counts=COUNTS
    )
    assert problems == []
    by = {d.sample.id: d.sample for d in drafts}
    assert sorted(by) == ["A001", "B001", "C001", "D001", "E001", "E002"]
    a = by["A001"]
    # K3.m is touched by 238/2026, so only the K4 fines are left
    assert a.gold_provision_ids[0] in PAIRS.values()
    assert parse_amounts(a.gold_answer).vnd == {2_000_000, 3_000_000}
    assert a.question == "Phạt bao nhiêu, 999.000 đồng à?"
    b = by["B001"]
    (past,) = b.gold_provision_ids
    assert past in PAIRS
    assert date(2020, 1, 1) <= b.as_of < date(2025, 1, 1)
    assert parse_amounts(b.gold_answer).vnd == {800_000, 1_000_000}
    (other,) = set(PAIRS) - {past}  # B and C never share a past provision
    assert by["C001"].gold_provision_ids == (other, PAIRS[other])
    assert parse_amounts(by["C001"].gold_answer).vnd == {
        800_000,
        1_000_000,
        2_000_000,
        3_000_000,
    }
    assert by["D001"].gold_provision_ids == (f"{L36}#D10.K2",)
    assert all(by[e].gold_answer == REFUSAL for e in ("E001", "E002"))
    assert all(not by[e].gold_provision_ids for e in ("E001", "E002"))
    sample_problems = [
        p
        for p in validate(list(by.values()), corpus, CURRENT)
        if not p.startswith("dataset:")
    ]
    assert sample_problems == []


def test_empty_llm_reply_is_a_problem_not_a_sample(tmp_path: Path) -> None:
    folder = _corpus(tmp_path)
    drafts, problems = draft(
        load_provisions(folder),
        load_corpus(folder),
        CURRENT,
        FakeChat(lambda m: "  \n"),
        counts=COUNTS,
    )
    assert drafts == []
    assert len(problems) == 6 and all("empty question" in p for p in problems)


def test_short_pool_is_reported(tmp_path: Path) -> None:
    folder = _corpus(tmp_path)
    _, problems = draft(
        load_provisions(folder),
        load_corpus(folder),
        CURRENT,
        FakeChat(_reply),
        counts={**COUNTS, "A": 5},
    )
    assert problems == ["group A: 2 candidates < 5"]


def test_main_writes_drafts_and_review_sheet(tmp_path: Path) -> None:
    out = tmp_path / "drafts"
    argv = [
        "--current",
        "2026-12-02",
        "--corpus",
        str(_corpus(tmp_path)),
        "--out",
        str(out),
    ]
    # default counts exceed the tiny corpus, so short pools make exit 1
    assert main(argv, FakeChat(_reply)) == 1
    samples = load_samples(out / "drafts.jsonl")
    # B (48 wanted) takes both pairs, so C is left empty and reported
    assert {s.category for s in samples} == {"A", "B", "D", "E"}
    sheet = (out / "review.md").read_text(encoding="utf-8")
    assert "## A001" in sheet and f"{D168}#D6.K4.b" in sheet


def test_main_without_deployment_fails_before_drafting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("AZURE_OPENAI_DRAFT_DEPLOYMENT", raising=False)
    out = tmp_path / "drafts"
    assert main(["--current", "2026-12-02", "--out", str(out)]) == 1
    assert "AZURE_OPENAI_DRAFT_DEPLOYMENT" in capsys.readouterr().err
    assert not out.exists()
