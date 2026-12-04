"""Acceptance tests for the M6a Postgres store and API startup."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, replace
from datetime import date, timedelta
from importlib import import_module
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import parse_qsl, quote, urlencode, urlsplit
from uuid import uuid4

import numpy as np
import pytest
from test_index_chunks import FINE, HEADING, VIOLATION
from test_m6a_step1b import FixedReranker
from test_m6a_step1b_fixes import MOTORBIKE, QUESTION, violation

from eval import validate_dataset
from luatgt import llm
from luatgt.api import main as api
from luatgt.generation.citations import REFUSAL
from luatgt.ingest import extract, index
from luatgt.ingest.consolidate import Provision, Version
from luatgt.retrieval import embed, expand, rerank
from luatgt.retrieval.hybrid import Dense

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from psycopg import Connection


DECREE = MOTORBIKE.document_id
LAW = "36/2024/QH15"
AMENDING_DECREE = "238/2026/NĐ-CP"
START = MOTORBIKE.valid_from
AMENDMENT = date(2026, 7, 1)
CONTENT_COLUMNS = {
    "documents": {
        "id",
        "title",
        "doc_type",
        "issuer",
        "issued_date",
        "effective_from",
        "effective_to",
        "status",
        "source_url",
        "raw_html_path",
    },
    "provisions": {
        "id",
        "document_id",
        "article",
        "clause",
        "point",
        "parent_id",
        "heading",
    },
    "provision_versions": {
        "id",
        "provision_id",
        "content",
        "context_header",
        "valid_from",
        "valid_to",
        "amended_by",
    },
    "references_": {
        "from_provision",
        "to_provision",
        "ref_type",
        "source",
        "confidence",
        "verified",
        "valid_from",
        "valid_to",
    },
    "violations": {
        "id",
        "provision_version_id",
        "vehicle_type",
        "behavior_text",
        "behavior_tags",
        "fine_min",
        "fine_max",
        "suspension_min_months",
        "suspension_max_months",
        "points_deducted",
        "other_penalties",
    },
    "chunks": {
        "id",
        "ord",
        "text",
        "document_id",
        "provision_ids",
        "valid_from",
        "valid_to",
        "embedding",
        "embedder",
    },
}


class CorpusEmbedder:
    name = "fixture-onnx-int8"

    def count_tokens(self, text: str) -> int:
        return len(text.split())

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        vectors = np.zeros((len(texts), 1024), dtype=np.float32)
        for vector, text in zip(vectors, texts, strict=True):
            if text == QUESTION:
                vector[0] = 1
            elif MOTORBIKE.text in text:
                vector[:2] = (1, 1)
            elif VIOLATION in text:
                vector[0] = 0.6
            else:
                vector[1] = 1
        return vectors


@dataclass(frozen=True)
class Corpus:
    folder: Path
    violations: Path
    sources: Path
    ids: set[str]


@dataclass(frozen=True)
class Database:
    conn: Connection
    url: str


@pytest.fixture
def database() -> Iterator[Database]:
    url = os.environ.get("LUATGT_TEST_DATABASE_URL")
    if not url:
        pytest.skip(
            "Set LUATGT_TEST_DATABASE_URL to run against Postgres 16 + pgvector"
        )

    import psycopg
    from psycopg import sql

    # Separate connections, including the API's, must see the same test schema.
    schema = f"m6a_step3_{uuid4().hex}"
    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query))
    query["options"] = (
        f"{query.get('options', '')} -c search_path={schema},public".strip()
    )
    scoped_url = parts._replace(query=urlencode(query, quote_via=quote)).geturl()
    with psycopg.connect(url, autocommit=True, connect_timeout=3) as admin:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            with psycopg.connect(scoped_url, connect_timeout=3) as conn:
                yield Database(conn, scoped_url)
        finally:
            admin.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema))
            )


@pytest.fixture
def corpus(tmp_path: Path) -> Corpus:
    folder = tmp_path / "consolidated"
    folder.mkdir()
    red_light_id = MOTORBIKE.provision_ids[0]
    article_id, clause_id, _ = red_light_id.split(".")
    clause_id = f"{article_id}.{clause_id}"
    other_point = f"{clause_id}.a"
    penalty_id = f"{article_id}.K12"
    other_penalty_id = f"{article_id}.K13"
    command_id = f"{AMENDING_DECREE}#D1"
    decree = [
        Provision(article_id, DECREE, "7", None, None, None, HEADING, ""),
        Provision(clause_id, DECREE, "7", "7", None, article_id, "", FINE),
        Provision(red_light_id, DECREE, "7", "7", "c", clause_id, "", MOTORBIKE.text),
        Provision(other_point, DECREE, "7", "7", "a", clause_id, "", VIOLATION),
        Provision(
            penalty_id,
            DECREE,
            "7",
            "12",
            None,
            article_id,
            "",
            "Ngoài việc bị phạt tiền, người điều khiển xe còn bị áp dụng các "
            "hình thức xử phạt bổ sung: thực hiện hành vi quy định tại điểm c "
            "khoản 7 Điều này thì bị tịch thu thiết bị.",
        ),
        Provision(
            other_penalty_id,
            DECREE,
            "7",
            "13",
            None,
            article_id,
            "",
            "Thực hiện hành vi quy định tại điểm c khoản 7 Điều này bị trừ 04 điểm.",
        ),
    ]
    law = [
        Provision(f"{LAW}#D10", LAW, "10", None, None, None, "Quy tắc chung", ""),
        Provision(
            f"{LAW}#D10.K1",
            LAW,
            "10",
            "1",
            None,
            f"{LAW}#D10",
            "",
            "Người tham gia giao thông đường bộ phải đi bên phải theo chiều đi của mình.",
        ),
    ]
    command = [
        Provision(
            command_id,
            AMENDING_DECREE,
            "1",
            None,
            None,
            None,
            "Sửa đổi, bổ sung",
            "Sửa đổi, bổ sung điểm c khoản 7 Điều 7.",
        )
    ]
    ids = set()
    for filename, provisions, start in (
        ("01-decree.json", decree, START),
        ("02-amendment.json", command, AMENDMENT),
        ("03-law.json", law, START - timedelta(days=1)),
    ):
        versions = []
        for provision in provisions:
            ids.add(provision.id)
            version = Version(
                provision.id, provision.heading, provision.text, start, None, None
            )
            if provision.id in {red_light_id, penalty_id}:
                versions.extend(
                    (
                        replace(version, valid_to=AMENDMENT),
                        replace(
                            version,
                            content=f"{version.content.rstrip('.;')} theo quy định.",
                            valid_from=AMENDMENT,
                            amended_by=command_id,
                        ),
                    )
                )
            else:
                versions.append(version)
        (folder / filename).write_text(
            json.dumps(
                {
                    "document_id": provisions[0].document_id,
                    "provisions": [asdict(provision) for provision in provisions],
                    "versions": [asdict(version) for version in versions],
                    "problems": [],
                },
                ensure_ascii=False,
                default=date.isoformat,
            ),
            encoding="utf-8",
        )

    red_light = replace(
        violation(MOTORBIKE, "motorbike"),
        fine_min=4_000_000,
        fine_max=6_000_000,
        points_deducted=4,
        other_penalties=("tịch thu thiết bị",),
        source_ids=(red_light_id, penalty_id, other_penalty_id),
    )
    records = (
        replace(red_light, valid_from=AMENDMENT),
        replace(
            red_light,
            provision_id=other_point,
            behavior_text=VIOLATION,
            fine_min=400_000,
            fine_max=600_000,
            points_deducted=None,
            other_penalties=(),
            source_ids=(other_point,),
        ),
        replace(red_light, valid_to=AMENDMENT),
    )
    violations = tmp_path / "violations.jsonl"
    violations.write_text(
        "".join(
            json.dumps(asdict(record), default=date.isoformat, ensure_ascii=False)
            + "\n"
            for record in records
        ),
        encoding="utf-8",
    )
    sources = tmp_path / "sources.yaml"
    sources.write_text(
        "".join(
            f'- id: "{document}"\n'
            f'  source_url: "https://example.invalid/{slug}"\n'
            f"  effective_to: {'2028-01-01' if document == DECREE else 'null'}\n"
            "  files:\n"
            f'    - path: "raw/{slug}.docx"\n'
            f'      sha256: "{"0" * 64}"\n'
            "  downloaded_at: 2026-11-30\n"
            "  verified_validity_from: null\n"
            for document, slug in (
                (DECREE, "decree"),
                (AMENDING_DECREE, "amendment"),
                (LAW, "law"),
            )
        ),
        encoding="utf-8",
    )
    return Corpus(folder, violations, sources, ids)


@pytest.fixture
def serving_models(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> CorpusEmbedder:
    model = CorpusEmbedder()
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.chdir(empty)
    monkeypatch.setenv("AZURE_OPENAI_ANSWER_DEPLOYMENT", "unit-test")
    monkeypatch.setenv("AZURE_OPENAI_DRAFT_DEPLOYMENT", "unit-test")
    monkeypatch.setattr(llm, "AzureChat", lambda _: llm.FakeChat(lambda _: REFUSAL))
    monkeypatch.setattr(embed, "OnnxEmbedder", lambda *args, **kwargs: model)
    monkeypatch.setattr(rerank, "OnnxReranker", lambda *args, **kwargs: FixedReranker())
    return model


def load_corpus(
    database: Database,
    corpus: Corpus,
    model: CorpusEmbedder,
    cache_dir: Path | None = None,
) -> dict[str, int]:
    loader = import_module("luatgt.db.load")
    return loader.load(
        database.conn,
        model,
        corpus.folder,
        corpus.violations,
        corpus.sources,
        cache_dir,
    )


def insert_feedback(conn: Connection) -> None:
    conn.execute(
        "INSERT INTO feedback (trace_id, rating, comment) VALUES (%s, %s, %s)",
        ("test-trace", 1, "Giải thích rõ ràng"),
    )


def assert_feedback_survived(conn: Connection) -> None:
    assert conn.execute(
        "SELECT trace_id, rating, comment FROM feedback"
    ).fetchall() == [("test-trace", 1, "Giải thích rõ ràng")]


def test_schema_is_idempotent_and_preserves_feedback(database: Database) -> None:
    # Task card criterion 1, SPEC §6 and M6a plan Decisions (2026-12-05).
    schema = import_module("luatgt.db.schema")
    conn = database.conn
    schema.apply(conn)
    insert_feedback(conn)
    schema.apply(conn)

    assert conn.execute(
        "SELECT 1 FROM pg_extension WHERE extname = 'vector'"
    ).fetchone()
    columns = conn.execute(
        "SELECT table_name, column_name FROM information_schema.columns "
        "WHERE table_schema = current_schema()"
    ).fetchall()
    expected_columns = {
        **CONTENT_COLUMNS,
        "feedback": {"id", "trace_id", "rating", "comment", "created_at"},
    }
    assert {
        (table, col) for table, names in expected_columns.items() for col in names
    } <= set(columns)
    assert ("provision_versions", "embedding") not in columns
    assert conn.execute(
        "SELECT format_type(atttypid, atttypmod), attnotnull FROM pg_attribute "
        "WHERE attrelid = 'chunks'::regclass AND attname = 'embedding'"
    ).fetchone() == ("vector(1024)", True)
    assert_feedback_survived(conn)


def test_loader_replaces_content_atomically_and_preserves_feedback(
    database: Database, corpus: Corpus, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Task card criterion 2, M6a plan Approach step 3 and SPEC §8.1.
    from psycopg import sql
    from psycopg.errors import CheckViolation

    conn = database.conn
    model = CorpusEmbedder()
    chunks = index.load_chunks(model.count_tokens, corpus.folder)
    texts = [chunk.text for chunk in chunks]
    cache_dir = tmp_path / "embeddings"
    expected_vectors = embed.encode_cached(model, texts, cache_dir)

    def unexpected_encode(_texts: Sequence[str]) -> np.ndarray:
        pytest.fail("Loader did not use the prewarmed embedding cache")

    with monkeypatch.context() as cached:
        cached.setattr(model, "encode", unexpected_encode)
        first = load_corpus(database, corpus, model, cache_dir)
        insert_feedback(conn)
        conn.execute("UPDATE chunks SET text = 'stale content'")
        conn.commit()
        second = load_corpus(database, corpus, model, cache_dir)

    for table in CONTENT_COLUMNS:
        statement = sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(table))
        assert conn.execute(statement).fetchone() == (first[table],)
        assert first[table] == second[table] > 0
    rows = conn.execute(
        "SELECT ord, id, text, embedding::text, embedder FROM chunks ORDER BY ord"
    ).fetchall()
    assert [(ord_, id_, text, name) for ord_, id_, text, _, name in rows] == [
        (ord_, chunk.id, chunk.text, model.name) for ord_, chunk in enumerate(chunks)
    ]
    np.testing.assert_array_equal(
        np.array([json.loads(vector) for _, _, _, vector, _ in rows], dtype=np.float32),
        expected_vectors,
    )
    assert_feedback_survived(conn)

    def content_rows() -> dict[str, list[tuple[str]]]:
        return {
            table: conn.execute(
                sql.SQL("SELECT row_to_json(t)::text FROM {} AS t ORDER BY 1").format(
                    sql.Identifier(table)
                )
            ).fetchall()
            for table in CONTENT_COLUMNS
        }

    # A database-side rejection exercises rollback during insertion.
    conn.execute("UPDATE documents SET title = 'previous corpus marker'")
    conn.execute(
        "ALTER TABLE chunks ADD CONSTRAINT reject_test_embedder "
        "CHECK (embedder <> 'rejected-embedder')"
    )
    before = content_rows()
    conn.commit()
    rejected = CorpusEmbedder()
    rejected.name = "rejected-embedder"
    with pytest.raises(CheckViolation, match="reject_test_embedder"):
        load_corpus(database, corpus, rejected)
    conn.rollback()
    assert content_rows() == before
    assert_feedback_survived(conn)


def test_read_back_matches_file_based_inputs(
    database: Database, corpus: Corpus
) -> None:
    # Task card criterion 3, M6a plan Approach step 3 and SPEC §§6, 7.2.
    model = CorpusEmbedder()
    chunks = index.load_chunks(model.count_tokens, corpus.folder)
    records = extract.load_violations(corpus.violations)
    graph = expand.load_graph(corpus.folder)
    red_light_id = MOTORBIKE.provision_ids[0]
    assert sum(red_light_id in chunk.provision_ids for chunk in chunks) == 2
    assert all(chunk.document_id != AMENDING_DECREE for chunk in chunks)
    assert len(graph[red_light_id]) >= 2

    load_corpus(database, corpus, model)
    store = import_module("luatgt.db.store")
    conn = database.conn
    assert store.read_chunks(conn) == chunks
    assert store.read_corpus_ids(conn) == corpus.ids
    assert store.read_violations(conn) == records
    assert store.read_graph(conn) == graph


def test_dense_search_matches_inner_product_ranking_and_tie_order(
    database: Database, corpus: Corpus
) -> None:
    # Task card criterion 4, M6a plan Decisions (2026-12-05) and SPEC §7.2.
    model = CorpusEmbedder()
    chunks = index.load_chunks(model.count_tokens, corpus.folder)
    vectors = model.encode([chunk.text for chunk in chunks])
    higher, tied = np.flatnonzero(vectors[:, 0] == 1).tolist()
    (middle,) = np.flatnonzero(vectors[:, 0] == np.float32(0.6)).tolist()
    load_corpus(database, corpus, model)
    store = import_module("luatgt.db.store")
    local = Dense(vectors, model)
    pg = store.PgDense(database.conn, model)

    assert pg.search(QUESTION, 2) == [higher, tied]
    for k, allowed in (
        (3, None),
        (1, {middle, tied}),
        (3, set()),
        (10, {middle, tied}),
    ):
        assert pg.search(QUESTION, k, allowed) == local.search(QUESTION, k, allowed)


def test_embedder_consistency_rejects_any_mismatched_chunk(
    database: Database, corpus: Corpus
) -> None:
    # Task card criterion 5 and SPEC §8.1 embedding consistency.
    model = CorpusEmbedder()
    load_corpus(database, corpus, model)
    store = import_module("luatgt.db.store")
    conn = database.conn
    store.check_embedder(conn, model.name)
    conn.execute("UPDATE chunks SET embedder = %s WHERE ord = 1", ("other-onnx-model",))

    with pytest.raises(RuntimeError) as error:
        store.check_embedder(conn, model.name)
    assert model.name in str(error.value)
    assert "other-onnx-model" in str(error.value)


def test_api_uses_postgres_inputs_and_preserves_e9(
    database: Database,
    corpus: Corpus,
    serving_models: CorpusEmbedder,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Task card criterion 6, M6a plan Approach step 3 and SPEC §§7.2, 8.1.
    chunks = index.load_chunks(serving_models.count_tokens, corpus.folder)
    records = extract.load_violations(corpus.violations)
    graph = expand.load_graph(corpus.folder)
    load_corpus(database, corpus, serving_models)
    database.conn.commit()
    monkeypatch.setenv("DATABASE_URL", database.url)

    def forbid_file_input(name: str):
        def fail(*args, **kwargs) -> None:
            pytest.fail(f"DB startup called file-based {name}")

        return fail

    for module, name in (
        (index, "load_chunks"),
        (expand, "load_graph"),
        (extract, "load_violations"),
        (validate_dataset, "load_corpus"),
        (embed, "encode_cached"),
    ):
        monkeypatch.setattr(module, name, forbid_file_input(name))

    pipeline = api.build_pipeline()
    store = import_module("luatgt.db.store")
    assert list(pipeline.chunks) == chunks
    assert pipeline.corpus_ids == corpus.ids
    assert pipeline.records is not None and list(pipeline.records) == records
    assert pipeline.graph == graph
    assert isinstance(pipeline.dense, store.PgDense)
    assert pipeline.dense.search(QUESTION, 1) == Dense(
        serving_models.encode([chunk.text for chunk in chunks]), serving_models
    ).search(QUESTION, 1)
    assert pipeline.temporal is True
    assert pipeline.retrieve_with == "both"
    assert pipeline.vehicle_filter is True
    assert pipeline.refuse_below == api.REFUSE_BELOW
    assert pipeline.earliest == min(chunk.valid_from for chunk in chunks)

    serving_models.name = "different-runtime-embedder"
    with pytest.raises(RuntimeError, match="different-runtime-embedder"):
        api.build_pipeline()


@pytest.mark.usefixtures("serving_models")
def test_api_keeps_file_based_startup_without_database_url(
    corpus: Corpus, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Task card criterion 6 (file fallback) and M6a plan Approach step 3.
    monkeypatch.delenv("DATABASE_URL", raising=False)
    chunks = index.load_chunks(CorpusEmbedder().count_tokens, corpus.folder)
    graph = expand.load_graph(corpus.folder)
    records = extract.load_violations(corpus.violations)
    chunk_loads = []

    def load_chunks(count_tokens, folder=None):
        chunk_loads.append(folder)
        return chunks

    monkeypatch.setattr(index, "load_chunks", load_chunks)
    monkeypatch.setattr(expand, "load_graph", lambda *args, **kwargs: graph)
    monkeypatch.setattr(extract, "load_violations", lambda *args, **kwargs: records)
    monkeypatch.setattr(
        validate_dataset, "load_corpus", lambda *args, **kwargs: corpus.ids
    )
    monkeypatch.setattr(
        embed, "encode_cached", lambda model, texts, cache_dir: model.encode(texts)
    )

    pipeline = api.build_pipeline()

    assert chunk_loads
    assert list(pipeline.chunks) == chunks
    assert isinstance(pipeline.dense, Dense)


def test_cli_requires_database_url(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Task card criterion 7 and M6a plan Approach step 3 (loader).
    monkeypatch.delenv("DATABASE_URL", raising=False)
    loader = import_module("luatgt.db.load")
    with pytest.raises(SystemExit) as error:
        loader.main([])

    output = capsys.readouterr()
    assert error.value.code not in (None, 0)
    assert "DATABASE_URL" in f"{error.value}\n{output.out}\n{output.err}"
