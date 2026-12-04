"""The tracer sends to the region in LANGFUSE_BASE_URL (keys are per region)."""

import sys
import types

import pytest

from luatgt.api import tracing


@pytest.mark.parametrize(
    ("env", "expected"),
    [
        (
            {"LANGFUSE_BASE_URL": "https://jp.cloud.langfuse.com"},
            "https://jp.cloud.langfuse.com",
        ),
        ({"LANGFUSE_HOST": "https://old.example"}, "https://old.example"),
        ({}, None),
    ],
)
def test_region_url(
    env: dict[str, str], expected: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, object] = {}
    monkeypatch.setitem(
        sys.modules,
        "langfuse",
        types.SimpleNamespace(Langfuse=lambda **kw: seen.update(kw)),
    )
    keys = {"LANGFUSE_PUBLIC_KEY": "pk", "LANGFUSE_SECRET_KEY": "sk"}
    tracing.make_tracer(keys | env)
    assert seen["base_url"] == expected
