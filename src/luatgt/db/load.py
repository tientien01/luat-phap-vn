"""Load the processed corpus into Postgres (SPEC §8.3: ingestion writes
directly to the DB). Content tables are replaced in one transaction;
`feedback` is kept.

    DATABASE_URL=postgresql://... uv run python -m luatgt.db.load

Restart the API after a reload: it keeps the chunk texts, BM25 index and
records it read at startup, while dense search reads the new vectors.
"""

import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

import psycopg
from pgvector.psycopg import register_vector
from psycopg.types.json import Jsonb

from luatgt.db import schema
from luatgt.ingest.extract import load_violations
from luatgt.ingest.index import doc_label, load_chunks
from luatgt.retrieval import embed
from luatgt.retrieval.expand import load_graph


class CountingEmbedder(embed.Embedder, Protocol):
    def count_tokens(self, text: str) -> int: ...


def _doc_type(document_id: str) -> str:
    if "/QH" in document_id:
        return "law"
    if "/NĐ-CP" in document_id:
        return "decree"
    if "/TT-" in document_id:
        return "circular"
    return "other"


def _path(p: dict[str, str | None]) -> str:
    parts = [doc_label(str(p["document_id"])), f"Điều {p['article']}"]
    if p["clause"] is not None:
        parts.append(f"Khoản {p['clause']}")
    if p["point"] is not None:
        parts.append(f"Điểm {p['point']}")
    return " > ".join(parts)


def load(
    conn: psycopg.Connection,
    embedder: CountingEmbedder,
    folder: Path,
    violations: Path,
    sources: Path,
    cache_dir: Path | None = None,
) -> dict[str, int]:
    import yaml  # dev/ingest dependency: the loader runs offline, not in the API

    docs = [
        json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))
    ]
    manifest = {
        e["id"]: e for e in yaml.safe_load(sources.read_text(encoding="utf-8")) or []
    }
    chunks = load_chunks(embedder.count_tokens, folder)
    if not chunks:  # a wrong path must not empty the served corpus
        raise ValueError(f"no chunks from {folder}; the database is unchanged")
    known = {p["id"] for d in docs for p in d["provisions"]}
    records = load_violations(violations)
    if not records:  # the API refuses to start without them (E9 filter, lookup)
        raise ValueError(
            f"no violation records in {violations}; the database is unchanged"
        )
    if missing := sorted({r.provision_id for r in records} - known):
        raise ValueError(  # checked before any write: the DB stays as it was
            f"{len(missing)} violation provisions are not in {folder}, e.g. {missing[0]}"
        )
    schema.apply(conn)
    conn.commit()
    register_vector(conn)
    vectors = embed.encode_cached(embedder, [c.text for c in chunks], cache_dir)
    graph = load_graph(folder)
    with conn.transaction(), conn.cursor() as cur:
        cur.execute(f"TRUNCATE {', '.join(schema.CONTENT)}")
        for d in docs:
            doc = d["document_id"]
            entry = manifest.get(doc, {})
            end = entry.get("effective_to")
            cur.execute(
                "INSERT INTO documents (id, title, doc_type, effective_from,"
                " effective_to, status, source_url) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (
                    doc,
                    doc_label(doc),
                    _doc_type(doc),
                    min(v["valid_from"] for v in d["versions"]),
                    end,
                    "expired" if end else "in_force",
                    entry.get("source_url"),
                ),
            )
        for d in docs:  # provisions are in reading order: parents first
            cur.executemany(
                "INSERT INTO provisions (id, document_id, article, clause, point,"
                " parent_id, heading) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                [
                    (
                        p["id"],
                        p["document_id"],
                        p["article"],
                        p["clause"],
                        p["point"],
                        p["parent_id"],
                        p["heading"],
                    )
                    for p in d["provisions"]
                ],
            )
        for d in docs:
            by_id = {p["id"]: p for p in d["provisions"]}
            cur.executemany(
                "INSERT INTO provision_versions (provision_id, content,"
                " context_header, valid_from, valid_to, amended_by)"
                " VALUES (%s,%s,%s,%s,%s,%s)",
                [
                    (
                        v["provision_id"],
                        v["content"],
                        _path(by_id[v["provision_id"]]),
                        v["valid_from"],
                        v["valid_to"],
                        v["amended_by"],
                    )
                    for v in d["versions"]
                ],
            )
        cur.executemany(  # graph order = insertion order, read back by id
            "INSERT INTO references_ (from_provision, to_provision, valid_from,"
            " valid_to) VALUES (%s,%s,%s,%s)",
            [
                (src, target, start, end)
                for target, edges in graph.items()
                for src, start, end in edges
            ],
        )
        cur.executemany(
            "INSERT INTO violations (provision_id, document_id, vehicle_type,"
            " behavior_text, fine_min, fine_max, org_fine_min, org_fine_max,"
            " suspension_min_months, suspension_max_months, points_deducted,"
            " other_penalties, source_ids, valid_from, valid_to)"
            " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            [
                (
                    r.provision_id,
                    r.document_id,
                    r.vehicle_type,
                    r.behavior_text,
                    r.fine_min,
                    r.fine_max,
                    r.org_fine_min,
                    r.org_fine_max,
                    r.suspension_min_months,
                    r.suspension_max_months,
                    r.points_deducted,
                    Jsonb(list(r.other_penalties)),
                    list(r.source_ids),
                    r.valid_from,
                    r.valid_to,
                )
                for r in records
            ],
        )
        cur.execute(  # the provision's version in force when the record starts
            "UPDATE violations v SET provision_version_id = pv.id"
            " FROM provision_versions pv WHERE pv.provision_id = v.provision_id"
            " AND pv.valid_from <= v.valid_from"
            " AND (pv.valid_to IS NULL OR v.valid_from < pv.valid_to)"
        )
        cur.executemany(
            "INSERT INTO chunks (id, ord, text, document_id, provision_ids,"
            " valid_from, valid_to, embedding, embedder)"
            " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            [
                (
                    c.id,
                    i,
                    c.text,
                    c.document_id,
                    list(c.provision_ids),
                    c.valid_from,
                    c.valid_to,
                    vectors[i],
                    embedder.name,
                )
                for i, c in enumerate(chunks)
            ],
        )
    with conn.cursor() as cur:
        return {
            t: cur.execute(f"SELECT count(*) FROM {t}").fetchone()[0]  # type: ignore[index]
            for t in (*reversed(schema.CONTENT), "feedback")
        }


def main(argv: Sequence[str] | None = None) -> int:
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("DATABASE_URL is not set")
    embedder = embed.OnnxEmbedder(embed.SERVING_DIR, embed.SERVING_MAX)  # API's model
    with psycopg.connect(url) as conn:
        counts = load(
            conn,
            embedder,
            Path(os.environ.get("LUATGT_CORPUS", "data/processed/consolidated")),
            Path("data/processed/violations.jsonl"),
            Path("data/sources.yaml"),
            Path("data/processed/e"),
        )
    print(json.dumps(counts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
