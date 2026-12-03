"""Acceptance tests for M4 step 6."""

import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

from luatgt.ingest.consolidate import Provision, Version

DECREE = "168/2024/NĐ-CP"
ARTICLE = f"{DECREE}#D6"
START = date(2025, 1, 1)
SUPPLEMENT = (
    "Thực hiện hành vi quy định tại điểm e khoản 5 Điều này còn bị tịch thu "
    "thiết bị phát tín hiệu ưu tiên lắp đặt, sử dụng trái quy định;"
)


def _provision(clause: str, text: str, point: str | None = None) -> Provision:
    clause_id = f"{ARTICLE}.K{clause}"
    pid, parent = (
        (clause_id, ARTICLE) if point is None else (f"{clause_id}.{point}", clause_id)
    )
    return Provision(pid, DECREE, "6", clause, point, parent, "", text)


def test_load_graph_keeps_existing_sanction_targets_and_excludes_other_references(
    tmp_path: Path,
) -> None:
    # M4 acceptance criterion 18; SPEC §§5.2, 7.2 and Interfaces (steps 3–7), load_graph.
    from luatgt.retrieval.expand import load_graph

    target = _provision(
        "5", "Lắp đặt thiết bị phát tín hiệu ưu tiên trái quy định;", "e"
    )
    deduction_target = _provision(
        "5", "Không chấp hành hiệu lệnh của đèn tín hiệu;", "a"
    )
    supplemental = _provision("15", SUPPLEMENT, "a")
    deduction = _provision(
        "16",
        "Thực hiện hành vi quy định tại điểm a khoản 5 Điều này bị trừ 04 điểm;",
        "a",
    )
    provisions = [
        Provision(
            ARTICLE, DECREE, "6", None, None, None, "Xử phạt người điều khiển xe", ""
        ),
        _provision("1", "Phạt tiền từ 400.000 đồng đến 600.000 đồng."),
        _provision(
            "1",
            "Không chấp hành hiệu lệnh, trừ các hành vi vi phạm quy định tại điểm a khoản 2 Điều này;",
            "a",
        ),
        _provision("2", "Phạt tiền từ 600.000 đồng đến 800.000 đồng."),
        _provision("2", "Dừng xe, đỗ xe trên cầu;", "a"),
        _provision("5", "Phạt tiền đối với các hành vi vi phạm sau đây:"),
        deduction_target,
        target,
        _provision(
            "15",
            "Ngoài việc bị phạt tiền, người điều khiển xe thực hiện hành vi vi phạm "
            "còn bị áp dụng các hình thức xử phạt bổ sung sau đây:",
        ),
        supplemental,
        _provision(
            "15",
            "Thực hiện hành vi quy định tại điểm a khoản 99 Điều này thì bị tịch thu xe;",
            "b",
        ),
        _provision(
            "16", "Người điều khiển xe còn bị trừ điểm giấy phép lái xe như sau:"
        ),
        deduction,
    ]
    versions = [Version(p.id, p.heading, p.text, START, None, None) for p in provisions]
    payload = {
        "document_id": DECREE,
        "provisions": [asdict(p) for p in provisions],
        "versions": [asdict(v) for v in versions],
    }
    (tmp_path / "168-2024.json").write_text(
        json.dumps(payload, default=date.isoformat, ensure_ascii=False),
        encoding="utf-8",
    )

    assert load_graph(tmp_path) == {
        target.id: [(supplemental.id, START, None)],
        deduction_target.id: [(deduction.id, START, None)],
    }


def test_expand_obeys_intervals_distinctness_hit_order_and_limit() -> None:
    # M4 acceptance criterion 19; SPEC §7.2 and Interfaces (steps 3–7), expand.
    from luatgt.ingest.index import Chunk
    from luatgt.retrieval.expand import expand

    def chunk(
        unit: str, valid_from: date = START, valid_to: date | None = None
    ) -> Chunk:
        pid = f"{ARTICLE}.{unit}"
        return Chunk(
            f"{pid}@{valid_from.isoformat()}",
            unit,
            DECREE,
            (pid,),
            valid_from,
            valid_to,
        )

    early, middle, late = date(2026, 1, 1), date(2026, 7, 1), date(2026, 12, 2)
    first_hit, second_hit = chunk("K5.e"), chunk("K5.a")
    supplement, deduction = chunk("K15.a"), chunk("K16.a")
    expired = chunk("K15.b", valid_to=early)
    expired_edge = chunk("K15.c")
    later_version = chunk("K15.d", valid_from=middle)
    chunks = [
        deduction,
        supplement,
        first_hit,
        second_hit,
        expired,
        expired_edge,
        later_version,
    ]
    graph = {
        first_hit.provision_ids[0]: [
            (second_hit.provision_ids[0], START, None),
            (expired.provision_ids[0], START, None),
            (expired_edge.provision_ids[0], START, early),
            (later_version.provision_ids[0], START, middle),
            (supplement.provision_ids[0], START, None),
        ],
        second_hit.provision_ids[0]: [
            (deduction.provision_ids[0], START, None),
            (supplement.provision_ids[0], START, None),
        ],
    }
    hits = [first_hit, second_hit]
    assert expand(hits, chunks, graph, (early, late)) == [supplement, deduction]
    assert expand(hits, chunks, graph, (early, late), limit=1) == [supplement]
    assert expand(list(reversed(hits)), chunks, graph, (early, late)) == [
        deduction,
        supplement,
    ]


def test_expand_requires_overlap_with_the_hit_version() -> None:
    # Codex branch review P4: a cross-period query must not attach a penalty
    # version to hit wording it never applied to.
    from luatgt.ingest.index import Chunk
    from luatgt.retrieval.expand import expand

    change = date(2026, 1, 1)
    old_hit = Chunk(
        f"{ARTICLE}.K5.e@2020", "old", DECREE, (f"{ARTICLE}.K5.e",), START, change
    )
    old_penalty = Chunk(
        f"{ARTICLE}.K15.a@2025", "old", DECREE, (f"{ARTICLE}.K15.a",), START, change
    )
    new_penalty = Chunk(
        f"{ARTICLE}.K15.a@2026", "new", DECREE, (f"{ARTICLE}.K15.a",), change, None
    )
    graph = {f"{ARTICLE}.K5.e": [(f"{ARTICLE}.K15.a", START, None)]}
    period = (START, date(2026, 12, 2))
    assert expand([old_hit], [old_penalty, new_penalty], graph, period) == [old_penalty]


def test_expand_follows_hit_ancestors_shares_limit_and_skips_laws(
    tmp_path: Path,
) -> None:
    # M4 round 2, accepted review finding 3: ancestor edges, fair cap, decree graph.
    from luatgt.ingest.index import Chunk
    from luatgt.retrieval.expand import expand, load_graph

    def chunk(pid: str, text: str) -> Chunk:
        return Chunk(f"{pid}@{START.isoformat()}", text, DECREE, (pid,), START, None)

    article = f"{DECREE}#D1"
    clause = f"{article}.K1"
    h1 = chunk(f"{clause}.a", "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;")
    h2 = chunk(f"{article}.K2.a", "Dừng xe, đỗ xe trên cầu;")
    a1 = chunk(f"{article}.K3.a", SUPPLEMENT)
    a2 = chunk(f"{article}.K3.b", "Tước quyền sử dụng giấy phép lái xe;")
    a3 = chunk(f"{article}.K3.c", "Buộc khôi phục lại tình trạng ban đầu;")
    b1 = chunk(f"{article}.K4.a", "Người điều khiển xe còn bị trừ 04 điểm;")
    chunks = [h1, h2, a1, a2, a3, b1]
    period = (START, START)
    ancestor_graph = {
        clause: [(a1.provision_ids[0], START, None)],
        article: [(a2.provision_ids[0], START, None)],
    }
    shared_graph = {
        h1.provision_ids[0]: [(c.provision_ids[0], START, None) for c in (a1, a2, a3)],
        h2.provision_ids[0]: [(b1.provision_ids[0], START, None)],
    }

    law = "36/2024/QH15"
    for doc_id, filename in ((law, "36-2024.json"), (DECREE, "168-2024.json")):
        root = f"{doc_id}#D1"
        provisions = [
            Provision(root, doc_id, "1", None, None, None, "Quy định chung", ""),
            Provision(f"{root}.K1", doc_id, "1", "1", None, root, "", h1.text),
            Provision(
                f"{root}.K2",
                doc_id,
                "1",
                "2",
                None,
                root,
                "",
                "Áp dụng biện pháp khắc phục hậu quả đối với hành vi quy định tại khoản 1 Điều này.",
            ),
        ]
        payload = {
            "document_id": doc_id,
            "provisions": [asdict(p) for p in provisions],
            "versions": [
                asdict(Version(p.id, p.heading, p.text, START, None, None))
                for p in provisions
            ],
        }
        (tmp_path / filename).write_text(
            json.dumps(payload, default=date.isoformat, ensure_ascii=False),
            encoding="utf-8",
        )

    assert {
        "ancestors": {c.id for c in expand([h1], chunks, ancestor_graph, period)},
        "limit_2": [
            c.id for c in expand([h1, h2], chunks, shared_graph, period, limit=2)
        ],
        "limit_5": [
            c.id for c in expand([h1, h2], chunks, shared_graph, period, limit=5)
        ],
        "decree_edges": load_graph(tmp_path),
    } == {
        "ancestors": {a1.id, a2.id},
        "limit_2": [a1.id, b1.id],
        "limit_5": [a1.id, b1.id, a2.id, a3.id],
        "decree_edges": {clause: [(f"{article}.K2", START, None)]},
    }
