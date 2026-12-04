"""Read the pipeline's inputs back from Postgres; dense search in pgvector
(SPEC §7.2 step 2b). Each reader returns exactly what its file-based
counterpart returns, in the same order (plan M6a step 3 parity)."""

from collections.abc import Collection, Iterator
from contextlib import contextmanager, nullcontext
from datetime import date

import psycopg
from psycopg_pool import ConnectionPool

from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.retrieval.embed import Embedder
from luatgt.retrieval.hybrid import Dense

Db = psycopg.Connection | ConnectionPool


@contextmanager
def connection(db: Db) -> Iterator[psycopg.Connection]:
    with db.connection() if isinstance(db, ConnectionPool) else nullcontext(db) as c:
        yield c


def read_chunks(conn: psycopg.Connection) -> list[Chunk]:
    rows = conn.execute(
        "SELECT id, text, document_id, provision_ids, valid_from, valid_to"
        " FROM chunks ORDER BY ord"
    ).fetchall()
    return [Chunk(i, t, d, tuple(p), f, e) for i, t, d, p, f, e in rows]


def read_corpus_ids(conn: psycopg.Connection) -> set[str]:
    return {r[0] for r in conn.execute("SELECT id FROM provisions")}


def read_violations(conn: psycopg.Connection) -> list[Violation]:
    cur = conn.execute(
        "SELECT provision_id, document_id, vehicle_type, behavior_text, fine_min,"
        " fine_max, suspension_min_months, suspension_max_months,"
        " points_deducted, other_penalties, source_ids, valid_from, valid_to,"
        " org_fine_min, org_fine_max FROM violations ORDER BY id"
    )
    names = [d.name for d in cur.description or []]
    out = []
    for row in cur:
        d = dict(zip(names, row, strict=True))
        d["other_penalties"] = tuple(d["other_penalties"])
        d["source_ids"] = tuple(d["source_ids"])
        out.append(Violation(**d))
    return out


def read_graph(
    conn: psycopg.Connection,
) -> dict[str, list[tuple[str, date, date | None]]]:
    graph: dict[str, list[tuple[str, date, date | None]]] = {}
    for src, target, start, end in conn.execute(
        "SELECT from_provision, to_provision, valid_from, valid_to"
        " FROM references_ ORDER BY id"
    ):
        graph.setdefault(target, []).append((src, start, end))
    return graph


def check_embedder(conn: psycopg.Connection, name: str) -> None:
    """Corpus and query vectors must come from one model (SPEC §8.1)."""
    stored = {r[0] for r in conn.execute("SELECT DISTINCT embedder FROM chunks")}
    if stored - {name}:
        raise RuntimeError(
            f"DB chunks embedded with {sorted(stored)}, API embedder is {name!r};"
            " reload with python -m luatgt.db.load"
        )


class PgDense(Dense):
    """`Dense` with the vectors in pgvector: exact inner-product search, ties
    by chunk order, so rankings match the in-memory search."""

    def __init__(self, db: Db, embedder: Embedder) -> None:
        self.db = db
        self.embedder = embedder

    def search(
        self, query: str, k: int, allowed: Collection[int] | None = None
    ) -> list[int]:
        if allowed is not None and not allowed:
            return []
        vec = self.embedder.encode([query])[0]
        text = "[" + ",".join(str(float(x)) for x in vec) + "]"  # exact float32
        where = "" if allowed is None else "WHERE ord = ANY(%(allowed)s)"
        with connection(self.db) as conn:
            rows = conn.execute(
                f"SELECT ord FROM chunks {where}"
                " ORDER BY embedding <#> %(q)s::vector, ord LIMIT %(k)s",
                {"q": text, "k": k, "allowed": sorted(allowed or [])},
            ).fetchall()
        return [r[0] for r in rows]
