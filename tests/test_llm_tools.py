"""Tool calling in the LLM layer and strict tool schemas (M9a step 4).

Source: docs/plans/active/m9a-agent-mcp.md "Step 4 detail" (Design: `llm`,
Strict schemas; Interface: `luatgt.llm`, `luatgt.agent.tools`) and
docs/product/agent.md 17.4. No network: `openai.AzureOpenAI` is replaced by a
fake, as tests/test_llm.py does.
"""

import dataclasses
import json
from types import SimpleNamespace
from typing import Any, ClassVar

import openai
import pytest

from luatgt.agent.tools import agent_tools, openai_tools
from luatgt.llm import AzureChat, FakeToolChat, ToolCall, ToolReply

ENV = {
    "AZURE_OPENAI_ENDPOINT": "https://unit-test.openai.azure.com/",
    "AZURE_OPENAI_API_KEY": "sk-unit-test-secret-123",
    "AZURE_OPENAI_API_VERSION": "2024-10-21",
}
MESSAGES = [{"role": "user", "content": "Vượt đèn đỏ bị phạt bao nhiêu?"}]
TOOLS = [{"type": "function", "function": {"name": "finish"}}]
FORCED = {"type": "function", "function": {"name": "finish"}}


class FakeAzureOpenAI:
    instances: ClassVar[list["FakeAzureOpenAI"]] = []

    def __init__(self, **kwargs: Any) -> None:
        self.init_kwargs = kwargs
        self.options: list[dict[str, Any]] = []
        self.create_kwargs: list[dict[str, Any]] = []
        self.response: Any = None
        FakeAzureOpenAI.instances.append(self)

    def with_options(self, **kwargs: Any) -> "FakeAzureOpenAI":
        self.options.append(kwargs)
        return self

    @property
    def chat(self) -> Any:
        return SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs: Any) -> Any:
        self.create_kwargs.append(kwargs)
        return self.response


def sdk_reply(
    content: str | None,
    tool_calls: list[tuple[str, str, str]] | None,
    usage: Any,
) -> Any:
    calls = (
        None
        if tool_calls is None
        else [
            SimpleNamespace(id=i, function=SimpleNamespace(name=n, arguments=a))
            for i, n, a in tool_calls
        ]
    )
    message = SimpleNamespace(content=content, tool_calls=calls)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)


def usage(prompt: int, completion: int, cached: int | None = None) -> Any:
    details = None if cached is None else SimpleNamespace(cached_tokens=cached)
    return SimpleNamespace(
        prompt_tokens=prompt,
        completion_tokens=completion,
        prompt_tokens_details=details,
    )


@pytest.fixture
def chat(monkeypatch: pytest.MonkeyPatch) -> AzureChat:
    for k, v in ENV.items():
        monkeypatch.setenv(k, v)
    FakeAzureOpenAI.instances = []
    monkeypatch.setattr(openai, "AzureOpenAI", FakeAzureOpenAI)
    return AzureChat("gpt-test")


# --- ToolCall / ToolReply ----------------------------------------------------


def test_tool_call_and_reply_are_frozen_dataclasses() -> None:
    call = ToolCall("c1", "finish", "{}")
    reply = ToolReply("hi")
    assert dataclasses.is_dataclass(call) and dataclasses.is_dataclass(reply)
    assert (call.id, call.name, call.arguments) == ("c1", "finish", "{}")
    with pytest.raises(dataclasses.FrozenInstanceError):
        call.name = "x"  # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        reply.content = "x"  # type: ignore[misc]


def test_tool_reply_defaults() -> None:
    reply = ToolReply(None)
    assert reply.content is None
    assert reply.tool_calls == ()
    assert (reply.prompt_tokens, reply.completion_tokens, reply.cached_tokens) == (
        0,
        0,
        0,
    )


# --- FakeToolChat ------------------------------------------------------------


def test_fake_tool_chat_replays_the_script_and_records_calls() -> None:
    first = ToolReply("một")
    second = ToolReply(None, (ToolCall("c1", "finish", "{}"),), 10, 5)
    fake = FakeToolChat([first, second])
    assert fake.name == "fake"
    assert fake.chat_tools(MESSAGES, TOOLS, timeout=12.5) is first
    assert fake.chat_tools(MESSAGES, TOOLS, tool_choice=FORCED, timeout=3.0) is second
    a, b = fake.calls
    assert a.messages == MESSAGES and a.tools == TOOLS
    assert a.tool_choice == "auto" and a.timeout == 12.5
    assert b.tool_choice == FORCED and b.timeout == 3.0


def test_fake_tool_chat_custom_name() -> None:
    assert FakeToolChat([], name="stub").name == "stub"


def test_fake_tool_chat_raises_an_exception_item() -> None:
    fake = FakeToolChat([RuntimeError("boom"), ToolReply("ok")])
    with pytest.raises(RuntimeError, match="boom"):
        fake.chat_tools(MESSAGES, TOOLS, timeout=1.0)
    assert fake.chat_tools(MESSAGES, TOOLS, timeout=1.0).content == "ok"


def test_fake_tool_chat_calls_a_function_item_with_the_messages() -> None:
    seen: list[Any] = []

    def reply(messages: list[dict[str, Any]]) -> ToolReply:
        seen.append(messages)
        return ToolReply("echo " + messages[-1]["content"])

    fake = FakeToolChat([reply])
    assert fake.chat_tools(MESSAGES, TOOLS, timeout=1.0).content == (
        "echo " + MESSAGES[-1]["content"]
    )
    assert seen == [MESSAGES]


def test_fake_tool_chat_past_the_script_is_an_assertion_error() -> None:
    fake = FakeToolChat([ToolReply("only")])
    fake.chat_tools(MESSAGES, TOOLS, timeout=1.0)
    with pytest.raises(AssertionError):
        fake.chat_tools(MESSAGES, TOOLS, timeout=1.0)


# --- AzureChat.chat_tools ------------------------------------------------------


def test_chat_tools_call_parameters(chat: AzureChat) -> None:
    (client,) = FakeAzureOpenAI.instances
    client.response = sdk_reply("xong", None, usage(10, 2))
    chat.chat_tools(MESSAGES, TOOLS, timeout=17.5)
    assert client.options == [{"timeout": 17.5, "max_retries": 0}]
    (kwargs,) = client.create_kwargs
    assert kwargs["model"] == "gpt-test"
    assert kwargs["messages"] == MESSAGES
    assert kwargs["tools"] == TOOLS
    assert kwargs["tool_choice"] == "auto"
    assert kwargs["temperature"] == 0


def test_chat_tools_passes_a_forced_tool_choice(chat: AzureChat) -> None:
    (client,) = FakeAzureOpenAI.instances
    client.response = sdk_reply("xong", None, usage(1, 1))
    chat.chat_tools(MESSAGES, TOOLS, tool_choice=FORCED, timeout=5.0)
    assert client.create_kwargs[0]["tool_choice"] == FORCED


def test_chat_tools_maps_tool_calls_and_usage(chat: AzureChat) -> None:
    (client,) = FakeAzureOpenAI.instances
    args = json.dumps({"type": "refusal", "text": "x", "rows": [], "citations": []})
    client.response = sdk_reply(
        None,
        [("call_1", "lookup_violation", "{}"), ("call_2", "finish", args)],
        usage(120, 30, cached=64),
    )
    reply = chat.chat_tools(MESSAGES, TOOLS, timeout=30.0)
    assert reply.content is None
    assert reply.tool_calls == (
        ToolCall("call_1", "lookup_violation", "{}"),
        ToolCall("call_2", "finish", args),
    )
    assert (reply.prompt_tokens, reply.completion_tokens, reply.cached_tokens) == (
        120,
        30,
        64,
    )


@pytest.mark.parametrize("cached", [None])
def test_chat_tools_cached_tokens_default_to_zero(
    chat: AzureChat, cached: int | None
) -> None:
    (client,) = FakeAzureOpenAI.instances
    client.response = sdk_reply("hi", None, usage(7, 3, cached=cached))
    reply = chat.chat_tools(MESSAGES, TOOLS, timeout=30.0)
    assert reply.content == "hi"
    assert reply.tool_calls == ()
    assert reply.cached_tokens == 0


def test_chat_tools_adds_to_usage_like_chat(chat: AzureChat) -> None:
    (client,) = FakeAzureOpenAI.instances
    client.response = sdk_reply("a", None, usage(100, 10))
    chat.chat_tools(MESSAGES, TOOLS, timeout=30.0)
    chat.chat_tools(MESSAGES, TOOLS, timeout=30.0)
    assert chat.usage == {"calls": 2, "prompt_tokens": 200, "completion_tokens": 20}


# --- agent_tools: strict schemas -----------------------------------------------

NAMES = {
    "resolve_date",
    "search_provisions",
    "lookup_violation",
    "compare_periods",
    "get_provision",
    "compute_total_fine",
    "finish",
}


def walk_objects(node: Any) -> list[dict[str, Any]]:
    """Every dict that is an object schema (has `properties`), at any depth."""
    found: list[dict[str, Any]] = []
    if isinstance(node, dict):
        if "properties" in node:
            found.append(node)
        for v in node.values():
            found += walk_objects(v)
    elif isinstance(node, list):
        for v in node:
            found += walk_objects(v)
    return found


def test_agent_tools_are_the_seven_tools_in_openai_shape() -> None:
    tools = agent_tools()
    assert {t["function"]["name"] for t in tools} == NAMES
    assert len(tools) == 7
    for t in tools:
        assert t["type"] == "function"
        assert t["function"]["description"]
        assert t["function"]["parameters"]["type"] == "object"


def test_strict_tools_have_strict_true_and_closed_required_objects() -> None:
    for t in agent_tools(strict=True):
        fn = t["function"]
        assert fn["strict"] is True
        objects = walk_objects(fn["parameters"])
        assert objects
        for obj in objects:
            assert obj["additionalProperties"] is False
            assert set(obj["required"]) == set(obj["properties"])


def test_strict_optional_fields_accept_null() -> None:
    by_name = {t["function"]["name"]: t["function"] for t in agent_tools()}
    props = by_name["lookup_violation"]["parameters"]["properties"]
    for optional in ("vehicle_type", "limit", "response_format"):
        assert "null" in json.dumps(props[optional]), optional
    search = by_name["search_provisions"]["parameters"]["properties"]
    for optional in ("as_of", "date_from", "date_to", "vehicle_type", "limit"):
        assert "null" in json.dumps(search[optional]), optional


def test_strict_required_fields_do_not_accept_null() -> None:
    by_name = {t["function"]["name"]: t["function"] for t in agent_tools()}
    lookup = by_name["lookup_violation"]["parameters"]["properties"]
    assert "null" not in json.dumps(lookup["behaviors"])
    assert "null" not in json.dumps(lookup["as_of"])


def test_strict_false_is_the_plain_openai_tools() -> None:
    assert agent_tools(strict=False) == openai_tools()
    assert all("strict" not in t["function"] for t in openai_tools())
