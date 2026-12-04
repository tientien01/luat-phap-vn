from luatgt.generation.citations import parse_citations


# Task card item 1 and SPEC §11.2: coordinated point-clause pairs in a real E6 answer.
def test_coordinated_point_clause_pairs_in_e6_answer() -> None:
    assert parse_citations(
        "theo điểm b khoản 9 và điểm b khoản 12 Điều 7 Nghị định 168/2024/NĐ-CP"
    ) == ["168/2024/NĐ-CP#D7.K9.b", "168/2024/NĐ-CP#D7.K12.b"]


# Task card item 2 and SPEC §11.2: repeated point letters in different clauses.
def test_coordinated_point_clause_pairs_with_repeated_point_k() -> None:
    assert parse_citations(
        "theo điểm k khoản 5 và điểm k khoản 16 Điều 6 Nghị định 168/2024/NĐ-CP"
    ) == ["168/2024/NĐ-CP#D6.K5.k", "168/2024/NĐ-CP#D6.K16.k"]


# Task card item 3 and SPEC §11.2: comma-separated clauses sharing a Law Article.
def test_comma_separated_clauses_sharing_a_law_article() -> None:
    assert parse_citations("khoản 3, khoản 5 Điều 6 Luật 36/2024/QH15") == [
        "36/2024/QH15#D6.K3",
        "36/2024/QH15#D6.K5",
    ]


# Task card item 4 and SPEC §11.2: points sharing a clause, followed by another clause.
def test_coordinated_points_sharing_a_clause_followed_by_a_clause() -> None:
    assert parse_citations(
        "điểm a, điểm b khoản 2 và khoản 4 Điều 7 Nghị định 100/2019/NĐ-CP"
    ) == ["100/2019/NĐ-CP#D7.K2.a", "100/2019/NĐ-CP#D7.K2.b", "100/2019/NĐ-CP#D7.K4"]


# Task card item 5 and SPEC §11.2: full citations retain their order and count.
def test_full_citations_joined_by_va_and_single_citation() -> None:
    decree_citation = "điểm c khoản 4 Điều 7 Nghị định 168/2024/NĐ-CP"
    law_citation = "khoản 2 Điều 9 Luật 36/2024/QH15"

    assert parse_citations(f"{decree_citation} và {law_citation}") == [
        "168/2024/NĐ-CP#D7.K4.c",
        "36/2024/QH15#D9.K2",
    ]
    assert parse_citations(decree_citation) == ["168/2024/NĐ-CP#D7.K4.c"]


# Task card item 6 and SPEC §11.2: sentence ends stop units from sharing an Article.
def test_unit_list_stops_at_sentence_end() -> None:
    assert parse_citations(
        "Xem khoản 3. Mức phạt theo khoản 5 Điều 6 Nghị định 168/2024/NĐ-CP"
    ) == ["168/2024/NĐ-CP#D6.K5"]
