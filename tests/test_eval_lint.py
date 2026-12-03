"""Dataset lint rules (plan M3, step 5b): one test per rule."""

from dataclasses import replace
from datetime import date

# isort: split
from eval.lint_dataset import lint, open_flags
from eval.schema import Sample
from luatgt.ingest.consolidate import Provision

D100, D168, L36 = "100/2019/NĐ-CP", "168/2024/NĐ-CP", "36/2024/QH15"


def _prov(pid: str, text: str) -> Provision:
    doc = pid.split("#")[0]
    return Provision(pid, doc, "6", "4", "b", None, "", text)


PROVS = {
    p.id: p
    for p in (
        _prov(
            f"{D168}#D6.K4.b",
            "Không thắt dây an toàn khi điều khiển xe chạy trên đường;",
        ),
        _prov(
            f"{D168}#D6.K9.a",
            "Điều khiển xe có nồng độ cồn vượt quá 50 miligam/100 mililít máu;",
        ),
        _prov(
            f"{D100}#D5.K3.b",
            "Không thắt dây an toàn khi điều khiển xe chạy trên đường;",
        ),
        _prov(f"{D100}#D5.K3.c", "Dừng xe, đỗ xe trên cầu;"),
        _prov(
            f"{D168}#D6.K5.c",
            "Chở người trên xe, trừ trường hợp chở người bệnh đi cấp cứu;",
        ),
    )
}
BASE = Sample(
    id="A001",
    question="Người lái xe ô tô không thắt dây an toàn bị phạt bao nhiêu tiền?",
    as_of=date(2026, 12, 2),
    gold_provision_ids=(f"{D168}#D6.K4.b",),
    gold_answer="Phạt tiền từ 800.000 đồng đến 1.000.000 đồng.",
    category="A",
    vehicle_type="car",
    split="dev",
    style="legal",
)


def _rules(*samples: Sample) -> set[tuple[str, str]]:
    return {(sid, rule) for sid, rule, _ in lint(samples, PROVS)}


def test_clean_sample_has_no_flag() -> None:
    assert _rules(BASE) == set()


def test_extra_ask_points_licence_or_how_punished() -> None:
    for q in (
        "Không thắt dây an toàn khi lái ô tô bị trừ bao nhiêu điểm?",
        "Lái ô tô không thắt dây an toàn bị tước giấy phép không?",
        "Lái ô tô không thắt dây an toàn bị xử phạt như thế nào?",
    ):
        assert ("A001", "extra-ask") in _rules(replace(BASE, question=q))


def test_vehicle_term_must_match_vehicle_type() -> None:
    q = "Người điều khiển xe không thắt dây an toàn bị phạt bao nhiêu tiền?"
    assert ("A001", "vehicle") in _rules(replace(BASE, question=q))
    moto = replace(BASE, vehicle_type="motorbike", question=q.replace("xe", "xe máy"))
    assert ("A001", "vehicle") not in _rules(moto)


def test_numbers_in_source_must_survive_mg_as_miligam() -> None:
    s = replace(BASE, gold_provision_ids=(f"{D168}#D6.K9.a",))
    dropped = replace(s, question="Lái ô tô có nồng độ cồn bị phạt bao nhiêu tiền?")
    kept = replace(
        s, question="Lái ô tô có nồng độ cồn vượt 50 mg/100 ml máu bị phạt bao nhiêu?"
    )
    assert ("A001", "number") in _rules(dropped)
    assert ("A001", "number") not in _rules(kept)


def test_exception_only_warns() -> None:
    s = replace(
        BASE,
        gold_provision_ids=(f"{D168}#D6.K5.c",),
        question="Lái ô tô chở người bị phạt bao nhiêu?",
    )
    flags = lint([s], PROVS)
    assert ("A001", "exception") in {(f[0], f[1]) for f in flags}
    assert open_flags(flags, set()) == []


def test_c_pair_must_be_the_same_behavior() -> None:
    same = replace(
        BASE,
        id="C001",
        category="C",
        gold_provision_ids=(f"{D100}#D5.K3.b", f"{D168}#D6.K4.b"),
    )
    other = replace(same, gold_provision_ids=(f"{D100}#D5.K3.c", f"{D168}#D6.K4.b"))
    assert ("C001", "pair") not in _rules(same)
    assert ("C001", "pair") in _rules(other)


def test_b_past_provision_used_once() -> None:
    b = replace(BASE, id="B001", category="B", gold_provision_ids=(f"{D100}#D5.K3.b",))
    assert _rules(b, replace(b, id="B002")) >= {
        ("B001", "b-reuse"),
        ("B002", "b-reuse"),
    }
    # same provision, another version with another fine (e.g. after 123/2021): fine
    other = replace(
        b, id="B002", gold_answer="Phạt tiền từ 600.000 đồng đến 1.000.000 đồng."
    )
    assert not {r for r in _rules(b, other) if r[1] == "b-reuse"}


def test_d_penalty_question_needs_penalty_gold() -> None:
    d = replace(
        BASE,
        id="D001",
        category="D",
        vehicle_type=None,
        gold_provision_ids=(f"{L36}#D10.K2",),
        question="Không thắt dây an toàn có bị phạt không?",
    )
    assert ("D001", "penalty-gold") in _rules(d)
    both = replace(d, gold_provision_ids=(f"{L36}#D10.K2", f"{D168}#D6.K4.b"))
    assert ("D001", "penalty-gold") not in _rules(both)


def test_accepted_flags_stop_gating() -> None:
    s = replace(
        BASE, question="Người điều khiển xe không thắt dây an toàn bị phạt bao nhiêu?"
    )
    flags = lint([s], PROVS)
    assert open_flags(flags, {("A001", "vehicle")}) == []
