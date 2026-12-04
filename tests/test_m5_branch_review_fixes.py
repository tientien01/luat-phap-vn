"""Regressions for the M5 cross-model branch review (plan M5 step 8)."""

import inspect
from datetime import date

import pytest
from fastapi.testclient import TestClient

from luatgt.api import main
from luatgt.generation.generate import Generated
from luatgt.ingest import extract
from luatgt.ingest.consolidate import Provision, Version, provision_id
from luatgt.ingest.index import Chunk

DOC = "168/2024/NĐ-CP"
CLAUSE = f"{DOC}#D7.K7"
CHUNK = Chunk(
    id=CLAUSE,
    text="Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng ...",
    document_id=DOC,
    provision_ids=(CLAUSE,),
    valid_from=date(2025, 1, 1),
    valid_to=None,
)
BOTH = (
    "Theo điểm z khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP và khoản 7 Điều 7 "
    "Nghị định 168/2024/NĐ-CP."
)


def test_a_citation_unknown_to_the_corpus_gets_no_source_card() -> None:
    # Finding 4: "điểm z khoản 7" must not borrow its parent Clause's text.
    gen = Generated(text=BOTH, ranked=(CHUNK,), context=(CHUNK,))
    assert [c.provision_id for c in main.citations(gen, known={CLAUSE})] == [CLAUSE]
    # without corpus ids (old callers) every resolvable id keeps its card
    assert f"{CLAUSE}.z" in {c.provision_id for c in main.citations(gen)}


class _Pipeline:
    corpus_ids = frozenset({CLAUSE})

    def answer(self, question: str, current: date, as_of: date | None) -> Generated:
        return Generated(text=BOTH, ranked=(CHUNK,), context=(CHUNK,))


def _client() -> TestClient:
    return TestClient(
        main.create_app(pipeline=_Pipeline(), today=lambda: date(2026, 6, 1))
    )  # type: ignore[arg-type]


def test_the_api_drops_cards_for_ids_outside_the_corpus() -> None:
    with _client() as client:
        body = client.post("/api/ask", json={"question": "phạt?"}).json()
    assert [c["provision_id"] for c in body["citations"]] == [CLAUSE]


@pytest.mark.parametrize("as_of", ["2025-01-01T00:00:00", "1735689600", "2025-1-1"])
def test_as_of_must_be_exactly_yyyy_mm_dd(as_of: str) -> None:
    # Finding 13.
    with _client() as client:
        response = client.post("/api/ask", json={"question": "phạt?", "as_of": as_of})
    assert response.status_code == 422


def test_health_runs_on_the_event_loop_not_the_worker_pool() -> None:
    # Finding 12: a sync route waits for a worker thread busy with /api/ask.
    app = main.create_app(pipeline=_Pipeline())  # type: ignore[arg-type]
    (route,) = [r for r in app.routes if getattr(r, "path", "") == "/api/health"]
    assert inspect.iscoroutinefunction(route.endpoint)  # type: ignore[attr-defined]


def test_build_pipeline_needs_the_answer_deployment_before_loading_models(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Finding 14.
    monkeypatch.setenv("AZURE_OPENAI_ANSWER_DEPLOYMENT", "")
    with pytest.raises(RuntimeError, match="AZURE_OPENAI_ANSWER_DEPLOYMENT"):
        main.build_pipeline()


def _prov(
    article: str,
    clause: str | None = None,
    point: str | None = None,
    *,
    heading: str = "",
    text: str = "",
) -> Provision:
    parent = None
    if point is not None:
        parent = provision_id(DOC, article, clause)
    elif clause is not None:
        parent = provision_id(DOC, article)
    return Provision(
        id=provision_id(DOC, article, clause, point),
        document_id=DOC,
        article=article,
        clause=clause,
        point=point,
        parent_id=parent,
        heading=heading,
        text=text,
    )


def test_conflicting_points_for_one_behavior_go_to_review() -> None:
    # Finding 7: two sentences giving 2 and 4 points to the same Point.
    extra = _prov(
        "7",
        "13",
        "a",
        text="Thực hiện hành vi quy định tại điểm c khoản 7 Điều này bị trừ điểm "
        "giấy phép lái xe 02 điểm. Thực hiện hành vi quy định tại khoản 7 "
        "Điều này bị trừ điểm giấy phép lái xe 04 điểm;",
    )
    provisions = [
        _prov("7", heading="Xử phạt người điều khiển xe ô tô vi phạm quy tắc"),
        _prov("7", "7", text="Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng đối với:"),
        _prov("7", "7", "c", text="Không chấp hành hiệu lệnh của đèn tín hiệu;"),
        _prov("7", "13", text="Ngoài việc bị phạt tiền, còn bị trừ điểm như sau:"),
        extra,
    ]
    versions = [
        Version(p.id, p.heading, p.text, date(2025, 1, 1), None, None)
        for p in provisions
    ]
    _, problems = extract.extract_document(DOC, provisions, versions)
    assert extra.id in problems
