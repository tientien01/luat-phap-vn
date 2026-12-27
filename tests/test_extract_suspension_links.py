"""Regression tests for linking "Thực hiện hành vi quy định tại ... bị tước"
clauses to Points per version (M9a group F review, 2026-12-23). Texts are
quoted from data/processed/consolidated."""

from datetime import date

from luatgt.ingest import extract
from luatgt.ingest.consolidate import Provision, Version, provision_id

CAR_TITLE = (
    "Xử phạt người điều khiển xe ô tô (bao gồm cả rơ moóc hoặc sơ mi rơ moóc "
    "được kéo theo) và các loại xe tương tự xe ô tô vi phạm quy định về điều "
    "kiện của phương tiện khi tham gia giao thông"
)
MOTORBIKE_TITLE = (
    "Xử phạt người điều khiển, người ngồi trên xe mô tô, xe gắn máy (kể cả xe "
    "máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn "
    "máy vi phạm quy tắc giao thông đường bộ"
)
ADDITIONAL = (
    "Ngoài việc bị phạt tiền, người điều khiển xe thực hiện hành vi vi phạm còn "
    "bị áp dụng các hình thức xử phạt bổ sung sau đây:"
)
EXEMPT_CARS = (
    "(trừ trường hợp xe ô tô từ 10 chỗ ngồi trở lên kinh doanh vận tải hành "
    "khách có niên hạn sử dụng vượt quá quy định về điều kiện kinh doanh của "
    "hình thức kinh doanh đã đăng ký nhưng chưa quá 20 năm tính từ năm sản "
    "xuất, xe ô tô dưới 10 chỗ ngồi kinh doanh vận tải hành khách)"
)
OVER_AGE = (
    "Điều khiển xe quá niên hạn sử dụng tham gia giao thông (đối với loại xe có "
    "quy định về niên hạn sử dụng);"
)
BRAKES = (
    "Điều khiển xe không đủ hệ thống hãm hoặc có đủ hệ thống hãm nhưng không có "
    "tác dụng, không đúng tiêu chuẩn an toàn kỹ thuật (kể cả rơ moóc và sơ mi rơ "
    "moóc)."
)

V1, V2, END = date(2020, 1, 1), date(2022, 1, 1), date(2025, 1, 1)
DECREE_100 = "100/2019/NĐ-CP"
DECREE_46 = "46/2016/NĐ-CP"

# (clause, point, text) of one unit in one version
Unit = tuple[str, str | None, str]


def _article(
    doc: str, article: str, title: str, eras: list[tuple[date, date, list[Unit]]]
) -> tuple[list[Provision], list[Version]]:
    provisions: dict[str, Provision] = {}
    versions: list[Version] = []

    def add(clause: str | None, point: str | None, text: str, a: date, b: date) -> None:
        pid = provision_id(doc, article, clause, point)
        if point is not None:
            parent: str | None = provision_id(doc, article, clause)
        elif clause is not None:
            parent = provision_id(doc, article)
        else:
            parent = None
        provisions.setdefault(
            pid, Provision(pid, doc, article, clause, point, parent, "", text)
        )
        heading = title if clause is None else ""
        versions.append(Version(pid, heading, text, a, b, None))

    for a, b, units in eras:
        add(None, None, "", a, b)
        for clause, point, text in units:
            add(clause, point, text, a, b)
    return list(provisions.values()), versions


def _suspension(
    records: list[extract.Violation], pid: str, day: date
) -> tuple[int | None, int | None]:
    (r,) = [
        r
        for r in records
        if r.provision_id == pid
        and r.valid_from <= day
        and (r.valid_to is None or day < r.valid_to)
    ]
    return r.suspension_min_months, r.suspension_max_months


def _decree_100_article_16() -> tuple[list[Provision], list[Version]]:
    # 2020: K5 fines, K6 additional penalties; 123/2021 (2022-01-01) renumbers:
    # K5 fines brakes etc., K7 fines over-age, K8 additional penalties.
    before: list[Unit] = [
        (
            "5",
            None,
            (
                "Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng đối với một "
                "trong các hành vi vi phạm sau đây:"
            ),
        ),
        ("5", "b", OVER_AGE),
        ("6", None, ADDITIONAL),
        (
            "6",
            "d",
            (
                "Thực hiện hành vi quy định tại điểm b, điểm c khoản 5 Điều "
                f"này bị tịch thu phương tiện {EXEMPT_CARS} và bị tước quyền sử dụng "
                "Giấy phép lái xe từ 01 tháng đến 03 tháng;"
            ),
        ),
    ]
    after: list[Unit] = [
        (
            "5",
            None,
            (
                "Phạt tiền từ 3.000.000 đồng đến 4.000.000 đồng đối với một "
                "trong các hành vi vi phạm sau đây:"
            ),
        ),
        ("5", "b", BRAKES),
        (
            "7",
            None,
            (
                "Phạt tiền từ 10.000.000 đồng đến 12.000.000 đồng đối với "
                "một trong các hành vi vi phạm sau đây:"
            ),
        ),
        (
            "7",
            "b",
            (
                "Điều khiển xe (kể cả rơ moóc và sơ mi rơ moóc) quá niên hạn "
                "sử dụng tham gia giao thông (đối với loại xe có quy định về niên hạn "
                "sử dụng);"
            ),
        ),
        ("8", None, ADDITIONAL),
        (
            "8",
            "a",
            (
                "Thực hiện hành vi quy định tại điểm a, điểm b khoản 3; khoản "
                "4; khoản 5; điểm c khoản 6; điểm a khoản 7 Điều này bị tước quyền sử "
                "dụng Giấy phép lái xe từ 01 tháng đến 03 tháng;"
            ),
        ),
        (
            "8",
            "d",
            (
                "Thực hiện hành vi quy định tại điểm b, điểm c khoản 7 Điều "
                f"này bị tịch thu phương tiện {EXEMPT_CARS} và bị tước quyền sử dụng "
                "Giấy phép lái xe từ 01 tháng đến 03 tháng;"
            ),
        ),
    ]
    return _article(DECREE_100, "16", CAR_TITLE, [(V1, V2, before), (V2, END, after)])


def test_over_age_car_before_123_2021_is_suspended_despite_exemption() -> None:
    # D16.K5.b 2020-2022: D16.K6.d's "(trừ trường hợp ...)" exempts cars from
    # confiscation only; it is no condition on the suspension.
    provisions, versions = _decree_100_article_16()
    records, problems = extract.extract_document(DECREE_100, provisions, versions)
    k5b = provision_id(DECREE_100, "16", "5", "b")
    assert _suspension(records, k5b, V1) == (1, 3)
    assert provision_id(DECREE_100, "16", "6", "d") not in problems


def test_brakes_after_123_2021_take_suspension_from_khoan_5_as_a_whole() -> None:
    # D16.K5.b 2022-2025 (brakes): D16.K8.a names "khoản 5" whole, so 01-03
    # months; the 2020 text of D16.K6.d must not leak into this version.
    provisions, versions = _decree_100_article_16()
    records, _ = extract.extract_document(DECREE_100, provisions, versions)
    k5b = provision_id(DECREE_100, "16", "5", "b")
    (later,) = [r for r in records if r.provision_id == k5b and r.valid_from == V2]
    assert _suspension(records, k5b, V2) == (1, 3)
    assert provision_id(DECREE_100, "16", "8", "a") in later.source_ids
    assert provision_id(DECREE_100, "16", "6", "d") not in later.source_ids


def test_over_age_car_after_123_2021_is_suspended_by_khoan_8_point_d() -> None:
    # D16.K7.b 2022-2025: D16.K8.d gives 01-03 months.
    provisions, versions = _decree_100_article_16()
    records, problems = extract.extract_document(DECREE_100, provisions, versions)
    k7b = provision_id(DECREE_100, "16", "7", "b")
    assert _suspension(records, k7b, V2) == (1, 3)
    assert provision_id(DECREE_100, "16", "8", "d") not in problems


def test_swerving_motorbike_46_2016_ignores_repeat_and_accident_parts() -> None:
    # 46/2016 D6.K9.b: D6.K12.c capitalises "Điểm"/"Khoản", joins a "tái phạm"
    # rule with "; " and adds a "mà gây tai nạn" sentence.
    k12c = (
        "Thực hiện hành vi quy định tại Điểm b, Điểm c Khoản 7; Khoản 9 Điều này "
        "bị tước quyền sử dụng Giấy phép lái xe từ 02 tháng đến 04 tháng; tái "
        "phạm hoặc vi phạm nhiều lần hành vi quy định tại Khoản 9 Điều này bị "
        "tước quyền sử dụng Giấy phép lái xe từ 03 tháng đến 05 tháng, tịch thu "
        "phương tiện. Thực hiện hành vi quy định tại một trong các Điểm, Khoản "
        "sau của Điều này mà gây tai nạn giao thông thì bị tước quyền sử dụng "
        "Giấy phép lái xe từ 02 tháng đến 04 tháng: Điểm a Khoản 1; Điểm b "
        "Khoản 7."
    )
    units: list[Unit] = [
        (
            "1",
            None,
            (
                "Phạt tiền từ 80.000 đồng đến 100.000 đồng đối với người điều "
                "khiển xe thực hiện một trong các hành vi vi phạm sau đây:"
            ),
        ),
        ("1", "a", "Không chấp hành hiệu lệnh, chỉ dẫn của biển báo hiệu;"),
        (
            "7",
            None,
            (
                "Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng đối với "
                "người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:"
            ),
        ),
        ("7", "b", "Điều khiển xe chạy quá tốc độ quy định trên 20 km/h;"),
        (
            "9",
            None,
            (
                "Phạt tiền từ 5.000.000 đồng đến 7.000.000 đồng đối với "
                "người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:"
            ),
        ),
        (
            "9",
            "b",
            (
                "Điều khiển xe lạng lách hoặc đánh võng trên đường bộ trong, "
                "ngoài đô thị;"
            ),
        ),
        ("12", None, ADDITIONAL),
        ("12", "c", k12c),
    ]
    start, end = date(2016, 8, 1), date(2020, 1, 1)
    provisions, versions = _article(
        DECREE_46, "6", MOTORBIKE_TITLE, [(start, end, units)]
    )
    records, problems = extract.extract_document(DECREE_46, provisions, versions)
    swerving = provision_id(DECREE_46, "6", "9", "b")
    speeding = provision_id(DECREE_46, "6", "7", "b")
    red_sign = provision_id(DECREE_46, "6", "1", "a")
    assert _suspension(records, swerving, start) == (2, 4)
    assert _suspension(records, speeding, start) == (2, 4)
    # only the accident sentence names Khoản 1: no suspension, review instead
    assert _suspension(records, red_sign, start) == (None, None)
    assert provision_id(DECREE_46, "6", "12", "c") in problems


def test_rules_split_only_where_a_part_starts_its_own_reference() -> None:
    joined = (
        "Thực hiện hành vi quy định tại Điểm b Khoản 7; Khoản 9 Điều này bị tước "
        "A; tái phạm hành vi quy định tại khoản 8a Điều này bị tước B"
    )
    assert extract._rules(joined) == [
        "Thực hiện hành vi quy định tại Điểm b Khoản 7; Khoản 9 Điều này bị tước A;",
        "tái phạm hành vi quy định tại khoản 8a Điều này bị tước B",
    ]


def test_khoan_8a_is_its_own_clause() -> None:
    text = "Thực hiện hành vi quy định tại khoản 8a Điều này bị tước ..."
    article = Provision(
        provision_id(DECREE_100, "5"), DECREE_100, "5", None, None, None, "", ""
    )
    assert extract._targets(article, text) == [provision_id(DECREE_100, "5", "8a")]
