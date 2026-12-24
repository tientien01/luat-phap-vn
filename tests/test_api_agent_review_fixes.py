"""Regression tests for the step 5 review (plan m9a 5f): the fallback note
reaches a streaming client with the first token, and a refusal gets no
"may be incomplete" note."""

from dataclasses import replace

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from agent_support import Rig
from test_api_agent import (
    ASK,
    FALLBACK_SCRIPTS,
    GENERATED,
    Pipe,
    client_for,
    note,
    stream_agent,
)


def test_a_streamed_fallback_shows_the_note_with_its_first_token() -> None:
    rig = Rig().start(FALLBACK_SCRIPTS["rejected"])
    with client_for(rig.agent, Pipe(tokens=True)) as client:
        events = stream_agent(client, "/api/ask")
    tokens = [d["text"] for name, d in events if name == "token"]
    assert tokens and tokens[0].startswith(note())
    assert events[-1][1]["answer"].startswith(note())


def test_a_fallback_that_refuses_gets_no_incomplete_note() -> None:
    refusal = replace(GENERATED, refusal="out_of_scope")
    rig = Rig().start(FALLBACK_SCRIPTS["rejected"])
    with client_for(rig.agent, Pipe(result=refusal)) as client:
        body = client.post("/api/ask", json=ASK).json()
    assert body["route"] == "fallback"
    assert not body["answer"].startswith(note())
    assert body["confidence"] == "low"
