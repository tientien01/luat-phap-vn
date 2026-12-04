from datetime import date

import pytest

from luatgt.ingest import extract
from luatgt.ingest.consolidate import Provision, Version, provision_id

DOCUMENT = "168/2024/NĐ-CP"
EFFECTIVE_FROM = date(2025, 1, 1)
MOTORBIKE_TITLE = (
    "Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, "
    "các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy "
    "vi phạm quy tắc giao thông đường bộ"
)
CAR_TITLE = "Xử phạt người điều khiển xe ô tô vi phạm quy tắc giao thông đường bộ"
FINE_4_TO_6 = (
    "Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng đối với người điều khiển xe "
    "thực hiện một trong các hành vi vi phạm sau đây:"
)
FINE_8_TO_10 = (
    "Phạt tiền từ 8.000.000 đồng đến 10.000.000 đồng đối với người điều khiển xe "
    "thực hiện một trong các hành vi vi phạm sau đây:"
)
RED_LIGHT = "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;"
SWERVING = "Điều khiển xe lạng lách hoặc đánh võng trên đường bộ;"
SWERVING_FINE = (
    "Phạt tiền từ 40.000.000 đồng đến 50.000.000 đồng đối với người điều khiển xe "
    "thực hiện hành vi điều khiển xe lạng lách, đánh võng trên đường bộ;"
)
ADDITIONAL_PENALTIES = (
    "Ngoài việc bị áp dụng hình thức xử phạt chính, người điều khiển xe thực hiện "
    "hành vi vi phạm còn bị áp dụng các hình thức xử phạt bổ sung sau đây:"
)
SUSPENSION = (
    "Thực hiện hành vi quy định tại điểm a, điểm b, điểm h, điểm i, điểm k khoản 9 "
    "Điều này bị tước quyền sử dụng giấy phép lái xe từ 10 tháng đến 12 tháng;"
)
DEDUCT_POINTS = (
    "Thực hiện hành vi quy định tại điểm đ khoản 4; điểm a khoản 6; "
    "điểm c, điểm d, điểm đ khoản 7; điểm a khoản 8 Điều này "
    "bị trừ điểm giấy phép lái xe 04 điểm;"
)


def _provision(
    article: str,
    clause: str | None = None,
    point: str | None = None,
    *,
    heading: str = "",
    text: str = "",
) -> Provision:
    parent_id = None
    if point is not None:
        parent_id = provision_id(DOCUMENT, article, clause)
    elif clause is not None:
        parent_id = provision_id(DOCUMENT, article)
    return Provision(
        id=provision_id(DOCUMENT, article, clause, point),
        document_id=DOCUMENT,
        article=article,
        clause=clause,
        point=point,
        parent_id=parent_id,
        heading=heading,
        text=text,
    )


def _versions(
    provisions: list[Provision], valid_from: date = EFFECTIVE_FROM
) -> list[Version]:
    return [
        Version(provision.id, provision.heading, provision.text, valid_from, None, None)
        for provision in provisions
    ]


@pytest.fixture
def article_7() -> list[Provision]:
    return [
        _provision("7", heading=MOTORBIKE_TITLE),
        _provision("7", "7", text=FINE_4_TO_6),
        _provision("7", "7", "c", text=RED_LIGHT),
        _provision("7", "9", text=FINE_8_TO_10),
        _provision("7", "9", "a", text=SWERVING),
        _provision("7", "12", text=ADDITIONAL_PENALTIES),
        _provision("7", "12", "b", text=SUSPENSION),
        _provision(
            "7",
            "13",
            text=(
                "Ngoài việc bị áp dụng hình thức xử phạt, người điều khiển xe thực hiện "
                "hành vi vi phạm còn bị trừ điểm giấy phép lái xe như sau:"
            ),
        ),
        _provision("7", "13", "b", text=DEDUCT_POINTS),
    ]


def test_fine_range_parses_vnd_and_requires_fine_phrase() -> None:
    # Source: M5 step 2 task card item 1, SPEC §5.3, and US-01 AC4.
    assert extract.fine_range(FINE_4_TO_6) == (4_000_000, 6_000_000)
    assert extract.fine_range("Mức thu từ 4.000.000 đồng đến 6.000.000 đồng.") is None


def test_suspension_range_parses_months_and_rejects_distinct_ranges() -> None:
    # Source: M5 step 2 task card item 2, SPEC §5.3, and US-01 AC4.
    short_suspension = (
        "Người điều khiển xe bị tước quyền sử dụng Giấy phép lái xe "
        "từ 01 tháng đến 03 tháng;"
    )
    assert extract.suspension_range(SUSPENSION) == (10, 12)
    assert extract.suspension_range(short_suspension) == (1, 3)
    assert extract.suspension_range(f"{SUSPENSION} {short_suspension}") is None


def test_points_parses_leading_zero() -> None:
    # Source: M5 step 2 task card item 3, SPEC §5.3, and US-01 AC4.
    assert extract.points(DEDUCT_POINTS) == 4


def test_vehicle_type_uses_earliest_phrase_in_article_title() -> None:
    # Source: M5 step 2 task card item 4 and SPEC §5.3.
    cases = (
        (MOTORBIKE_TITLE, "motorbike"),
        (
            (
                "Xử phạt người điều khiển máy kéo, xe máy chuyên dùng "
                "vi phạm quy tắc giao thông đường bộ"
            ),
            "tractor",
        ),
        ("Xử phạt người đi bộ vi phạm quy tắc giao thông đường bộ", "pedestrian"),
        ("Xử phạt người điều khiển xe ô tô, xe gắn máy", "car"),
        ("Xử phạt người điều khiển xe gắn máy, xe ô tô", "motorbike"),
        ("Xử phạt người điều khiển xe máy chuyên dùng", "tractor"),
        ("Xử phạt người điều khiển xe đạp", "bicycle"),
        ("Phạm vi điều chỉnh", None),
    )
    for title, expected in cases:
        assert extract.vehicle_type(title) == expected, title


def test_extract_document_links_article_7_fines_suspension_and_points(
    article_7: list[Provision],
) -> None:
    # Source: M5 step 2 task card item 5, SPEC §5.3, and US-01 AC4.
    records, _ = extract.extract_document(DOCUMENT, article_7, _versions(article_7))
    red_light_id = provision_id(DOCUMENT, "7", "7", "c")
    swerving_id = provision_id(DOCUMENT, "7", "9", "a")
    assert sorted(record.provision_id for record in records) == sorted(
        [red_light_id, swerving_id]
    )

    by_id = {record.provision_id: record for record in records}
    red_light = by_id[red_light_id]
    assert red_light.vehicle_type == "motorbike"
    assert (red_light.fine_min, red_light.fine_max) == (4_000_000, 6_000_000)
    assert red_light.points_deducted == 4
    assert (red_light.suspension_min_months, red_light.suspension_max_months) == (
        None,
        None,
    )
    assert set(red_light.source_ids) >= {
        provision_id(DOCUMENT, "7", "7"),
        red_light_id,
        provision_id(DOCUMENT, "7", "13", "b"),
    }

    swerving = by_id[swerving_id]
    assert (swerving.fine_min, swerving.fine_max) == (8_000_000, 10_000_000)
    assert (swerving.suspension_min_months, swerving.suspension_max_months) == (10, 12)
    assert swerving.points_deducted is None


def test_extract_document_keeps_fine_clause_without_points() -> None:
    # Source: M5 step 2 task card item 6 and M5 plan step 2.
    article = _provision("6", heading=CAR_TITLE)
    clause = _provision("6", "12", text=SWERVING_FINE)
    provisions = [article, clause]

    records, _ = extract.extract_document(DOCUMENT, provisions, _versions(provisions))

    (record,) = records
    assert record.provision_id == clause.id
    assert record.behavior_text == SWERVING_FINE
    assert (record.fine_min, record.fine_max) == (40_000_000, 50_000_000)


def test_extract_document_keeps_warning_clause_without_fine() -> None:
    # Source: M5 step 2 task card item 7 and M5 plan step 2.
    article = _provision("6", heading=CAR_TITLE)
    warning = _provision("6", "1a", text="Phạt cảnh cáo đối với người điều khiển xe.")
    provisions = [article, warning]

    records, _ = extract.extract_document(DOCUMENT, provisions, _versions(provisions))

    (record,) = records
    assert record.provision_id == warning.id
    assert (record.fine_min, record.fine_max) == (None, None)


def test_extract_document_distinguishes_confiscation_from_referencing_fine() -> None:
    # Source: M5 step 2 task card item 8, SPEC §5.3, and M5 plan step 2.
    article = _provision("6", heading=CAR_TITLE)
    clause = _provision("6", "12", text=SWERVING_FINE)
    referencing_fine = _provision(
        "6",
        "13",
        text=(
            "Phạt tiền từ 50.000.000 đồng đến 70.000.000 đồng đối với người điều khiển "
            "xe thực hiện hành vi quy định tại khoản 12 Điều này mà gây tai nạn giao thông."
        ),
    )
    confiscation = _provision(
        "6",
        "14",
        text=(
            "Tịch thu phương tiện đối với người điều khiển xe tái phạm hành vi điều khiển "
            "xe lạng lách, đánh võng quy định tại khoản 12 Điều này."
        ),
    )
    provisions = [article, clause, referencing_fine, confiscation]

    records, _ = extract.extract_document(DOCUMENT, provisions, _versions(provisions))

    assert sorted(record.provision_id for record in records) == sorted(
        [clause.id, referencing_fine.id]
    )
    by_id = {record.provision_id: record for record in records}
    assert by_id[clause.id].other_penalties == (confiscation.text,)
    fine = by_id[referencing_fine.id]
    assert (fine.fine_min, fine.fine_max) == (50_000_000, 70_000_000)


def test_extract_document_splits_changed_versions_and_merges_equal_intervals() -> None:
    # Source: M5 step 2 task card item 9 and M5 plan step 2.
    first = date(2020, 1, 1)
    fine_change = date(2021, 1, 1)
    behavior_change = date(2022, 1, 1)
    article = _provision("7", heading=MOTORBIKE_TITLE)
    clause = _provision("7", "7", text=FINE_4_TO_6)
    point = _provision("7", "7", "c", text=RED_LIGHT)
    provisions = [article, clause, point]
    article_version, clause_version = _versions([article, clause], first)
    amended_text = "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông khi rẽ phải;"
    original_point = Version(point.id, "", RED_LIGHT, first, behavior_change, None)
    amended_point = Version(point.id, "", amended_text, behavior_change, None, None)

    records, _ = extract.extract_document(
        DOCUMENT,
        provisions,
        [article_version, clause_version, original_point, amended_point],
    )
    assert [
        (record.valid_from, record.valid_to, record.behavior_text)
        for record in sorted(records, key=lambda record: record.valid_from)
    ] == [(first, behavior_change, RED_LIGHT), (behavior_change, None, amended_text)]

    original_clause = Version(clause.id, "", FINE_4_TO_6, first, fine_change, None)
    amended_clause = Version(clause.id, "", FINE_8_TO_10, fine_change, None, None)
    records, _ = extract.extract_document(
        DOCUMENT,
        provisions,
        [
            article_version,
            original_clause,
            amended_clause,
            original_point,
            amended_point,
        ],
    )
    assert [
        (
            record.valid_from,
            record.valid_to,
            record.behavior_text,
            record.fine_min,
            record.fine_max,
        )
        for record in sorted(records, key=lambda record: record.valid_from)
    ] == [
        (first, fine_change, RED_LIGHT, 4_000_000, 6_000_000),
        (fine_change, behavior_change, RED_LIGHT, 8_000_000, 10_000_000),
        (behavior_change, None, amended_text, 8_000_000, 10_000_000),
    ]

    unchanged_point = Version(point.id, "", RED_LIGHT, behavior_change, None, None)
    records, _ = extract.extract_document(
        DOCUMENT,
        provisions,
        [article_version, clause_version, original_point, unchanged_point],
    )
    (record,) = records
    assert (record.valid_from, record.valid_to, record.behavior_text) == (
        first,
        None,
        RED_LIGHT,
    )


def test_extract_document_requires_article_heading_to_start_with_xu_phat() -> None:
    # Source: M5 step 2 task card item 10 and M5 plan step 2.
    for heading in (
        "Phạm vi điều chỉnh",
        "Quy định về Xử phạt người điều khiển xe ô tô",
    ):
        provisions = [
            _provision("6", heading=heading),
            _provision("6", "12", text=SWERVING_FINE),
        ]
        records, _ = extract.extract_document(
            DOCUMENT, provisions, _versions(provisions)
        )
        assert records == [], heading


def test_extract_document_reports_unparseable_fine_and_ambiguous_suspension() -> None:
    # Source: M5 step 2 task card item 11 and M5 plan step 2.
    bad_fine = _provision(
        "7",
        "7",
        text="Phạt tiền đối với người điều khiển xe thực hiện hành vi sau đây:",
    )
    red_light = _provision("7", "7", "c", text=RED_LIGHT)
    ambiguous_suspension = _provision(
        "7",
        "12",
        "b",
        text=(
            f"{SUSPENSION} còn bị tước quyền sử dụng giấy phép lái xe "
            "từ 01 tháng đến 03 tháng;"
        ),
    )
    provisions = [
        _provision("7", heading=MOTORBIKE_TITLE),
        bad_fine,
        red_light,
        _provision("7", "9", text=FINE_8_TO_10),
        _provision("7", "9", "a", text=SWERVING),
        _provision("7", "12", text=ADDITIONAL_PENALTIES),
        ambiguous_suspension,
    ]

    records, problems = extract.extract_document(
        DOCUMENT, provisions, _versions(provisions)
    )

    assert red_light.id in problems
    assert ambiguous_suspension.id in problems
    assert red_light.id not in {record.provision_id for record in records}


def test_extract_document_fine_amounts_appear_verbatim_in_sources(
    article_7: list[Provision],
) -> None:
    # Source: M5 step 2 task card item 12, SPEC §5.3, and US-01 AC4.
    versions = _versions(article_7)
    source_text = {version.provision_id: version.content for version in versions}

    records, _ = extract.extract_document(DOCUMENT, article_7, versions)

    assert len(records) == 2
    for record in records:
        for amount in (record.fine_min, record.fine_max):
            assert amount is not None
            literal = f"{amount:,}".replace(",", ".")
            assert any(
                literal in source_text[source_id] for source_id in record.source_ids
            ), (
                record.provision_id,
                literal,
                record.source_ids,
            )


# Regressions from the M5 spot check (data/reports/
# spot_check_violations_2026-12-04_reviewed.yaml), on the real wording.
SUSPENSION_THEN_ACCIDENT = (
    "Thực hiện hành vi quy định tại điểm c khoản 5; khoản 7 Điều này bị tước "
    "quyền sử dụng Giấy phép lái xe từ 02 tháng đến 04 tháng. Thực hiện hành vi "
    "quy định tại một trong các điểm, khoản sau của Điều này mà gây tai nạn giao "
    "thông thì bị tước quyền sử dụng Giấy phép lái xe từ 02 tháng đến 04 tháng: "
    "điểm c khoản 7 Điều này;"
)


def _one_point_article(extra: str, *, title: str = CAR_TITLE) -> list[Provision]:
    return [
        _provision("5", heading=title),
        _provision("5", "4", text=FINE_4_TO_6),
        _provision("5", "4", "a", text=RED_LIGHT),
        _provision("5", "7", text=FINE_8_TO_10),
        _provision("5", "7", "c", text=SWERVING),
        _provision("5", "11", text=ADDITIONAL_PENALTIES),
        _provision("5", "11", "c", text=extra),
    ]


def _by_id(provisions: list[Provision]) -> dict[str, extract.Violation]:
    records, _ = extract.extract_document(DOCUMENT, provisions, _versions(provisions))
    return {r.provision_id: r for r in records}


def test_unconditional_sentence_counts_when_a_later_sentence_is_conditional() -> None:
    # 100/2019 D5.K11.c (spot check #14): the accident sentence is separate.
    provisions = _one_point_article(SUSPENSION_THEN_ACCIDENT)
    records, problems = extract.extract_document(
        DOCUMENT, provisions, _versions(provisions)
    )
    swerving = {r.provision_id: r for r in records}[
        provision_id(DOCUMENT, "5", "7", "c")
    ]
    assert (swerving.suspension_min_months, swerving.suspension_max_months) == (2, 4)
    assert provision_id(DOCUMENT, "5", "11", "c") in swerving.source_ids
    assert provision_id(DOCUMENT, "5", "11", "c") in problems  # the accident part


def test_parenthesized_condition_only_holds_back_its_own_group() -> None:
    # 46/2016 D23.K8.a (spot check #21): "(trường hợp ...)" qualifies Khoản 4 only.
    text = (
        "Thực hiện hành vi quy định tại Khoản 4 (trường hợp vượt trên 50% đến "
        "100% số người quy định được phép chở của phương tiện); Điểm c Khoản 7 "
        "Điều này bị tước quyền sử dụng Giấy phép lái xe từ 01 tháng đến 03 tháng;"
    )
    by_id = _by_id(_one_point_article(text))
    swerving = by_id[provision_id(DOCUMENT, "5", "7", "c")]
    red_light = by_id[provision_id(DOCUMENT, "5", "4", "a")]
    assert (swerving.suspension_min_months, swerving.suspension_max_months) == (1, 3)
    assert red_light.suspension_min_months is None


def test_points_with_a_vehicle_qualifier_apply_to_that_vehicle_only() -> None:
    # 168/2024 D21.K13.a (spot check #13).
    text = (
        "Thực hiện hành vi quy định tại điểm c khoản 7 Điều này bị trừ điểm "
        "giấy phép lái xe (khi điều khiển xe ô tô) 02 điểm;"
    )
    car = _by_id(_one_point_article(text))[provision_id(DOCUMENT, "5", "7", "c")]
    assert car.points_deducted == 2
    assert any(text in o for o in car.other_penalties)  # condition stays readable

    tractor_title = "Xử phạt người điều khiển máy kéo vi phạm quy tắc giao thông"
    tractor = _by_id(_one_point_article(text, title=tractor_title))[
        provision_id(DOCUMENT, "5", "7", "c")
    ]
    assert tractor.points_deducted is None
    assert any(text in o for o in tractor.other_penalties)


def test_a_record_ends_when_a_source_text_changes() -> None:
    # 100/2019 D5.K3.h (spot check #19): D5.K11.b is amended on 2022-01-01.
    first, amended = date(2020, 1, 1), date(2022, 1, 1)
    old = (
        "Thực hiện hành vi quy định tại điểm a khoản 4; điểm c khoản 7 Điều này "
        "bị tước quyền sử dụng Giấy phép lái xe từ 01 tháng đến 03 tháng;"
    )
    new = old.replace("điểm a khoản 4; ", "")
    provisions = _one_point_article(old)
    extra_id = provision_id(DOCUMENT, "5", "11", "c")
    versions = [v for v in _versions(provisions, first) if v.provision_id != extra_id]
    versions += [
        Version(extra_id, "", old, first, amended, None),
        Version(extra_id, "", new, amended, None, None),
    ]
    records, _ = extract.extract_document(DOCUMENT, provisions, versions)
    swerving = [
        (r.valid_from, r.valid_to, r.suspension_min_months)
        for r in records
        if r.provision_id == provision_id(DOCUMENT, "5", "7", "c")
    ]
    assert swerving == [(first, amended, 1), (amended, None, 1)]


def test_organization_only_lead_is_not_an_individual_fine() -> None:
    # 100/2019 D28.K8 (spot check #11, fixed in 7c5b4cf without a test).
    provisions = [
        _provision("28", heading="Xử phạt các hành vi vi phạm quy định về vận tải"),
        _provision(
            "28",
            "8",
            text=(
                "Phạt tiền từ 20.000.000 đồng đến 40.000.000 đồng đối với đơn vị "
                "sản xuất, lắp ráp, nhập khẩu thiết bị giám sát hành trình của xe "
                "ô tô thực hiện một trong các hành vi sau:"
            ),
        ),
        _provision("28", "8", "b", text="Không báo cáo về việc cập nhật Firmware;"),
    ]
    (record,) = _by_id(provisions).values()
    assert (record.fine_min, record.fine_max) == (None, None)
    assert (record.org_fine_min, record.org_fine_max) == (20_000_000, 40_000_000)


def test_a_later_sentence_without_its_own_reference_goes_to_review() -> None:
    # Review finding: "Trường hợp gây tai nạn ..." names no Point itself.
    text = (
        "Thực hiện hành vi quy định tại điểm c khoản 7 Điều này bị tước quyền sử "
        "dụng Giấy phép lái xe từ 01 tháng đến 03 tháng. Trường hợp gây tai nạn "
        "giao thông thì bị tước quyền sử dụng Giấy phép lái xe từ 02 tháng đến "
        "04 tháng."
    )
    provisions = _one_point_article(text)
    records, problems = extract.extract_document(
        DOCUMENT, provisions, _versions(provisions)
    )
    swerving = {r.provision_id: r for r in records}[
        provision_id(DOCUMENT, "5", "7", "c")
    ]
    assert (swerving.suspension_min_months, swerving.suspension_max_months) == (1, 3)
    assert provision_id(DOCUMENT, "5", "11", "c") in problems


def test_qualified_points_need_a_known_matching_vehicle() -> None:
    # Review finding: an unknown qualifier must not match an Article with no vehicle.
    text = (
        "Thực hiện hành vi quy định tại điểm c khoản 7 Điều này bị trừ điểm giấy "
        "phép lái xe (khi điều khiển xe chở người bốn bánh có gắn động cơ) 02 điểm;"
    )
    title = "Xử phạt chủ phương tiện vi phạm quy định liên quan đến giao thông"
    record = _by_id(_one_point_article(text, title=title))[
        provision_id(DOCUMENT, "5", "7", "c")
    ]
    assert record.points_deducted is None


def test_conditional_repeat_offence_with_trailing_semicolon_stays_in_others() -> None:
    # 168/2024 D32.K17.d: the trailing ";" must not count as a last group.
    repeat = (
        "Tái phạm hành vi quy định tại khoản 7 Điều này (trong trường hợp chở vượt "
        "trên 100% số người quy định được phép chở của phương tiện);"
    )
    provisions = [
        *_one_point_article(SUSPENSION)[:5],
        _provision("5", "17", text="Tịch thu phương tiện đối với chủ xe thực hiện:"),
        _provision("5", "17", "d", text=repeat),
    ]
    swerving = _by_id(provisions)[provision_id(DOCUMENT, "5", "7", "c")]
    assert any(repeat in o for o in swerving.other_penalties)
