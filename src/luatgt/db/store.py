"""Read the pipeline's inputs back from Postgres; dense search in pgvector
(SPEC §7.2 step 2b). Each reader returns exactly what its file-based
counterpart returns, in the same order (plan M6a step 3 parity)."""

from collections.abc import Collection, Iterator, Sequence
from contextlib import contextmanager, nullcontext
from datetime import date
from typing import Any

import psycopg
from psycopg_pool import ConnectionPool

from luatgt.db.schema import ASK_DAYS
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


_VIOLATION_COLUMNS = (
    "provision_id, document_id, vehicle_type, behavior_text, fine_min,"
    " fine_max, suspension_min_months, suspension_max_months,"
    " points_deducted, other_penalties, source_ids, valid_from, valid_to,"
    " org_fine_min, org_fine_max"
)


def _violations(cur: psycopg.Cursor[Any]) -> list[Violation]:
    names = [d.name for d in cur.description or []]
    out = []
    for row in cur:
        d = dict(zip(names, row, strict=True))
        d["other_penalties"] = tuple(d["other_penalties"])
        d["source_ids"] = tuple(d["source_ids"])
        out.append(Violation(**d))
    return out


def read_violations(conn: psycopg.Connection) -> list[Violation]:
    return _violations(
        conn.execute(f"SELECT {_VIOLATION_COLUMNS} FROM violations ORDER BY id")
    )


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
    hint = "load the corpus with python -m luatgt.db.load"
    try:
        stored = {r[0] for r in conn.execute("SELECT DISTINCT embedder FROM chunks")}
    except psycopg.errors.UndefinedTable:
        conn.rollback()
        raise RuntimeError(f"the database has no tables; {hint}") from None
    if not stored:
        raise RuntimeError(f"the database has no chunks; {hint}")
    if stored - {name}:
        raise RuntimeError(
            f"DB chunks embedded with {sorted(stored)}, API embedder is {name!r};"
            " reload with python -m luatgt.db.load"
        )


class PgDense(Dense):
    """`Dense` with the vectors in pgvector: exact inner-product search, ties
    by chunk order, so rankings match the in-memory search. Results are
    positions in `chunks`, the list the API loaded at startup, matched by
    chunk id, so a reload of the DB under a running API cannot shift them;
    chunks added by the reload stay unseen until a restart."""

    def __init__(
        self, db: Db, embedder: Embedder, chunks: Sequence[Chunk] | None = None
    ) -> None:
        self.db = db
        self.embedder = embedder
        self.chunks = chunks  # None: positions are the DB's `ord` (no reload safety)
        self.ids = [c.id for c in chunks or []]
        self.pos = {c: i for i, c in enumerate(self.ids)}

    def search(
        self, query: str, k: int, allowed: Collection[int] | None = None
    ) -> list[int]:
        if allowed is not None and not allowed:
            return []
        vec = self.embedder.encode([query])[0]
        text = "[" + ",".join(str(float(x)) for x in vec) + "]"  # exact float32
        key = "ord" if self.chunks is None else "id"
        where = "" if allowed is None else f"WHERE {key} = ANY(%(allowed)s)"
        keys = sorted(set(allowed or []))
        with connection(self.db) as conn:
            rows = conn.execute(
                f"SELECT {key} FROM chunks {where}"
                " ORDER BY embedding <#> %(q)s::vector, ord LIMIT %(k)s",
                {
                    "q": text,
                    "k": k,
                    "allowed": keys
                    if self.chunks is None
                    else [self.ids[i] for i in keys],
                },
            ).fetchall()
        if self.chunks is None:
            return [r[0] for r in rows]
        return [self.pos[r[0]] for r in rows if r[0] in self.pos]


class PgStore:
    """History, structured lookup and feedback for the API (SPEC §9)."""

    def __init__(self, db: Db) -> None:
        self.db = db

    def history(self, provision_id: str) -> list[dict[str, Any]] | None:
        with connection(self.db) as conn:  # one statement: one snapshot
            rows = conn.execute(
                "SELECT v.content, v.valid_from, v.valid_to, v.amended_by"
                " FROM provisions p LEFT JOIN provision_versions v"
                " ON v.provision_id = p.id WHERE p.id = %s"
                " ORDER BY v.valid_from, v.id",
                (provision_id,),
            ).fetchall()
        if not rows:
            return None
        return [
            {"provision_id": provision_id, "content": c, "valid_from": f,
             "valid_to": t, "amended_by": a}
            for c, f, t, a in rows
            if f is not None  # a provision with no version: LEFT JOIN nulls
        ]  # fmt: skip

    def violations(
        self, vehicle_type: str | None, tag: str | None, as_of: date, limit: int
    ) -> list[Violation]:
        with connection(self.db) as conn:
            return _violations(
                conn.execute(
                    f"SELECT {_VIOLATION_COLUMNS} FROM violations"
                    " WHERE valid_from <= %(d)s AND (valid_to IS NULL OR %(d)s < valid_to)"
                    " AND (%(v)s::text IS NULL OR vehicle_type = %(v)s)"
                    # strpos, not LIKE: a user's % or _ is plain text
                    " AND (%(t)s::text IS NULL"
                    " OR strpos(lower(behavior_text), lower(%(t)s)) > 0)"
                    " ORDER BY id LIMIT %(n)s",
                    {"d": as_of, "v": vehicle_type, "t": tag, "n": limit},
                )
            )

    def take_ask(self, day: date, cap: int | None, units: int = 1) -> bool:
        """Count `units` on `day` unless `cap` units are counted already; no
        cap counts them in any case (an ask admitted before)."""
        sql = (
            "INSERT INTO ask_days (day, asks) VALUES (%(day)s, %(units)s) "
            "ON CONFLICT (day) DO UPDATE SET asks = ask_days.asks + %(units)s "
            "WHERE %(cap)s::int IS NULL OR ask_days.asks < %(cap)s::int "
            "RETURNING asks"
        )
        values = {"day": day, "units": units, "cap": cap}
        with connection(self.db) as conn:
            try:
                row = conn.execute(sql, values).fetchone()
            except psycopg.errors.UndefinedTable:
                conn.rollback()
                conn.execute(ASK_DAYS)
                row = conn.execute(sql, values).fetchone()
            conn.commit()
        return row is not None

    def add_feedback(self, trace_id: str, rating: int, comment: str | None) -> None:
        with connection(self.db) as conn:
            conn.execute(
                "INSERT INTO feedback (trace_id, rating, comment) VALUES (%s, %s, %s)",
                (trace_id, rating, comment),
            )
            conn.commit()


def _read_only(conn: psycopg.Connection) -> None:
    conn.autocommit = True  # reads only; no idle-in-transaction sessions
    conn.execute("SET default_transaction_read_only = on")
    conn.execute("SET statement_timeout = '15s'")


def open_reader(url: str, max_size: int = 4, timeout: float = 10.0) -> ConnectionPool:
    """A pool for public read paths (`/mcp`, SPEC §17.5): give it a role with
    SELECT only (`schema.READER_ROLE_SQL`); every session is also read-only,
    so a write fails even under a wider role. Raises when no connection opens
    within `timeout` (a wrong URL fails startup, not the first call); a call
    waits at most `timeout` for a free connection."""
    pool = ConnectionPool(
        url,
        min_size=1,
        max_size=max_size,
        timeout=timeout,
        kwargs={"connect_timeout": max(1, int(timeout))},
        configure=_read_only,
        check=ConnectionPool.check_connection,
        open=True,
    )
    try:
        pool.wait(timeout=timeout)
    except Exception:
        pool.close()
        raise
    return pool
