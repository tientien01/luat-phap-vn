"""Plan m8 A9: the more-favorable-law note reaches the client in the SSE
`done` answer, which the web UI renders (web/src/components/Turn.tsx)."""

import json
from typing import cast

from fastapi.testclient import TestClient
from test_favorable_note import CITE, PAST, TODAY, Search, _today, chunk

from luatgt.api.main import create_app
from luatgt.api.tracing import NoopTracer
from luatgt.generation.favorable import NOTE
from luatgt.generation.generate import Pipeline
from luatgt.llm import FakeChat
from luatgt.retrieval.hybrid import Dense


def _done(today_max: int) -> str:
    pipeline = Pipeline(
        chat=FakeChat(lambda _: CITE),
        chunks=[chunk()],
        dense=cast(Dense, Search()),
        temporal=True,
        records=[PAST, _today(today_max)],
    )
    app = create_app(pipeline=pipeline, today=lambda: TODAY, tracer=NoopTracer())
    with TestClient(app) as client:
        response = client.post(
            "/api/ask",
            json={"question": "Ô tô vượt đèn đỏ bị phạt bao nhiêu?",
                  "as_of": "2024-10-25", "stream": True},
        )  # fmt: skip
    done = response.text.split("event: done\ndata: ")[1].split("\n")[0]
    return str(json.loads(done)["answer"])


def test_stream_done_answer_ends_with_note() -> None:
    assert _done(2_000_000).endswith(NOTE)


def test_stream_done_answer_heavier_today_has_no_note() -> None:
    assert NOTE not in _done(6_000_000)
