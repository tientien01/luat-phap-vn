"""Plan m8 A9: the more-favorable-law note reaches the client in the SSE
`done` answer, which the web UI renders (web/src/components/Turn.tsx)."""

import json
from datetime import date
from typing import cast

from fastapi.testclient import TestClient
from test_favorable_note import PAST, TODAY, Search, _today

from luatgt.api.main import create_app
from luatgt.api.tracing import NoopTracer
from luatgt.generation.favorable import NOTE
from luatgt.generation.generate import Pipeline
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeChat
from luatgt.retrieval.hybrid import Dense


def test_stream_done_answer_ends_with_note() -> None:
    chunk = Chunk("0", "Quy định", "100/2019/NĐ-CP", ("p1",), date(2000, 1, 1), None)
    pipeline = Pipeline(
        chat=FakeChat(lambda _: "Mức phạt là 5.000.000 đồng."),
        chunks=[chunk],
        dense=cast(Dense, Search()),
        temporal=True,
        records=[PAST, _today(2_000_000)],
    )
    app = create_app(pipeline=pipeline, today=lambda: TODAY, tracer=NoopTracer())
    with TestClient(app) as client:
        response = client.post(
            "/api/ask",
            json={"question": "Ô tô vượt đèn đỏ bị phạt bao nhiêu?",
                  "as_of": "2024-10-25", "stream": True},
        )  # fmt: skip
    done = response.text.split("event: done\ndata: ")[1].split("\n")[0]
    assert json.loads(done)["answer"].endswith(NOTE)
