"""CachedToolChat: replies of a tool-calling model stored by request.

Source: docs/plans/completed/m9a-agent-mcp.md "Step 6 detail" (Interface,
`luatgt.llm.CachedToolChat`; Design: `--repeat` adds the repeat index to the
cache key). `FakeToolChat` is the inner model; the cache file is in tmp_path.
"""

from pathlib import Path
from typing import Any

import pytest

from luatgt.llm import CachedToolChat, FakeToolChat, ToolCall, ToolReply

MSGS: list[dict[str, Any]] = [
    {"role": "user", "content": "Vượt đèn đỏ phạt bao nhiêu?"}
]
TOOLS: list[dict[str, Any]] = [{"type": "function", "function": {"name": "finish"}}]
REPLY = ToolReply(
    "nội dung",
    (ToolCall("call_1", "lookup_violation", '{"behaviors": ["đèn đỏ"]}'),),
    prompt_tokens=120,
    completion_tokens=30,
    cached_tokens=64,
)
OTHER = ToolReply("khác", (), 1, 2, 0)


def call(model: Any, msgs: list[dict[str, Any]] = MSGS, **kw: Any) -> ToolReply:
    kw.setdefault("timeout", 10.0)
    return model.chat_tools(msgs, TOOLS, **kw)


def test_hit_returns_equal_reply_without_calling_inner(tmp_path: Path) -> None:
    inner = FakeToolChat([REPLY])
    cached = CachedToolChat(inner, tmp_path / "c.json")
    first = call(cached)
    second = call(cached)
    assert first == REPLY
    assert second == REPLY
    assert len(inner.calls) == 1
    assert cached.hits == 1


def test_different_messages_do_not_share(tmp_path: Path) -> None:
    inner = FakeToolChat([REPLY, OTHER])
    cached = CachedToolChat(inner, tmp_path / "c.json")
    assert call(cached) == REPLY
    assert call(cached, [{"role": "user", "content": "câu khác"}]) == OTHER
    assert cached.hits == 0


def test_tool_choice_is_part_of_the_key(tmp_path: Path) -> None:
    inner = FakeToolChat([REPLY, OTHER])
    cached = CachedToolChat(inner, tmp_path / "c.json")
    assert call(cached) == REPLY
    forced = {"type": "function", "function": {"name": "finish"}}
    assert call(cached, tool_choice=forced) == OTHER


def test_different_repeat_never_shares(tmp_path: Path) -> None:
    path = tmp_path / "c.json"
    inner = FakeToolChat([REPLY, OTHER])
    assert call(CachedToolChat(inner, path, repeat=0)) == REPLY
    assert call(CachedToolChat(inner, path, repeat=1)) == OTHER
    assert len(inner.calls) == 2


def test_same_repeat_shares_across_instances(tmp_path: Path) -> None:
    path = tmp_path / "c.json"
    call(CachedToolChat(FakeToolChat([REPLY]), path, repeat=2))
    inner = FakeToolChat([])
    again = CachedToolChat(inner, path, repeat=2)
    assert call(again) == REPLY
    assert inner.calls == []
    assert again.hits == 1


def test_timeout_is_not_in_the_key(tmp_path: Path) -> None:
    inner = FakeToolChat([REPLY])
    cached = CachedToolChat(inner, tmp_path / "c.json")
    call(cached, timeout=5.0)
    assert call(cached, timeout=40.0) == REPLY
    assert len(inner.calls) == 1


def test_exception_is_raised_and_not_stored(tmp_path: Path) -> None:
    path = tmp_path / "c.json"
    inner = FakeToolChat([RuntimeError("429"), REPLY])
    cached = CachedToolChat(inner, path)
    with pytest.raises(RuntimeError, match="429"):
        call(cached)
    assert not path.exists() or "429" not in path.read_text(encoding="utf-8")
    assert call(cached) == REPLY  # the retry reaches inner again
    assert len(inner.calls) == 2
    assert cached.hits == 0


def test_cache_file_persists(tmp_path: Path) -> None:
    path = tmp_path / "sub" / "c.json"
    call(CachedToolChat(FakeToolChat([REPLY]), path))
    assert path.exists()


def test_name_and_usage_come_from_the_inner_model(tmp_path: Path) -> None:
    inner = FakeToolChat([], name="gpt-test")
    inner.usage = {"calls": 3}  # type: ignore[attr-defined]
    cached = CachedToolChat(inner, tmp_path / "c.json")
    assert cached.name == "gpt-test"
    assert cached.usage is inner.usage  # type: ignore[attr-defined]


def test_name_is_part_of_the_key(tmp_path: Path) -> None:
    path = tmp_path / "c.json"
    call(CachedToolChat(FakeToolChat([REPLY], name="m1"), path))
    inner = FakeToolChat([OTHER], name="m2")
    assert call(CachedToolChat(inner, path)) == OTHER
