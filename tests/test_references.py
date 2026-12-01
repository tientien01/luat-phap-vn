"""Reference extraction on real phrases from Decrees 100/2019 and 168/2024."""

from luatgt.ingest.references import extract

D = "168/2024/NĐ-CP"


def _to(text: str, article: str = "9", clause: str | None = "1") -> list[str]:
    refs, _ = extract(D, f"{D}#D{article}.K{clause}.z", article, text, clause)
    return [r.to_provision.split("#")[1] for r in refs]


def test_lists_resolve_to_this_article() -> None:
    text = (
        "Thực hiện hành vi quy định tại điểm a khoản 6; điểm a, điểm b khoản 7; "
        "điểm a, điểm b, điểm c, điểm d khoản 8 Điều này bị tước quyền"
    )
    assert _to(text) == ["D9.K6.a", "D9.K7.a", "D9.K7.b"] + [
        f"D9.K8.{x}" for x in "abcd"
    ]


def test_parenthetical_forms() -> None:
    assert _to("quy định tại Điều 23 (điểm l khoản 3), Điều 31 (khoản 2, khoản 3)") == [
        "D23.K3.l",
        "D31.K2",
        "D31.K3",
    ]
    # 100/2019 Art. 82: a parenthetical inside one reference list
    assert _to(
        "Điểm q khoản 1; điểm d, điểm đ (trong trường hợp người vi phạm là người "
        "dưới 16 tuổi và điều khiển phương tiện), điểm e khoản 3 Điều 8;"
    ) == ["D8.K1.q", "D8.K3.d", "D8.K3.đ", "D8.K3.e"]


def test_this_clause_and_bare_clause() -> None:
    assert _to("hành vi quy định tại điểm b khoản này", clause="4") == ["D9.K4.b"]
    assert _to("Điểm e Khoản này", clause="1") == ["D9.K1.e"]
    assert _to("trừ trường hợp quy định tại khoản 2") == ["D9.K2"]
    assert _to("theo quy định tại khoản 2 Điều 5 Nghị định này") == ["D5.K2"]


def test_other_documents_and_quotes_are_not_internal() -> None:
    refs, ext = extract(
        D, f"{D}#D9.K1", "9", "theo quy định tại Điều 6 Luật Xử lý vi phạm hành chính"
    )
    assert refs == [] and ext[0].text.startswith("Điều 6 Luật Xử lý")
    # quoted amendment text belongs to the amended document
    assert (
        _to("Sửa đổi như sau: “c) Thực hiện hành vi quy định tại khoản 6 Điều này;”")
        == []
    )


def test_this_law_is_internal() -> None:
    refs, ext = extract(
        "36/2024/QH15", "36/2024/QH15#D5", "5", "quy định tại Điều 13 của Luật này"
    )
    assert [r.to_provision for r in refs] == ["36/2024/QH15#D13"] and ext == []
    _, ext = extract(
        "36/2024/QH15",
        "36/2024/QH15#D5",
        "5",
        "theo Điều 6 của Luật Xử lý vi phạm hành chính",
    )
    assert len(ext) == 1
