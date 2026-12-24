"""LLM provider abstraction (SPEC §8.1): Azure OpenAI chat and a test fake."""

import hashlib
import json
import os
import uuid
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import openai

_ENV_VARS = (
    "AZURE_OPENAI_ENDPOINT",
    "AZURE_OPENAI_API_KEY",
    "AZURE_OPENAI_API_VERSION",
)


class ChatModel(Protocol):
    name: str

    def chat(self, messages: list[dict[str, str]]) -> str: ...


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: str  # JSON text as the model wrote it


@dataclass(frozen=True)
class ToolReply:
    """One model reply in a tool-calling loop (SPEC §17.4)."""

    content: str | None
    tool_calls: tuple[ToolCall, ...] = ()
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cached_tokens: int = 0  # prompt tokens served from the prompt cache


class ToolChatModel(Protocol):
    """Tool calling in the OpenAI schema, so any OpenAI-compatible server
    (Azure, vLLM) can drive the agent loop."""

    name: str

    def chat_tools(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        *,
        tool_choice: str | dict[str, Any] = "auto",
        timeout: float,
    ) -> ToolReply: ...


class MalformedReply(openai.OpenAIError):
    """A response the loop cannot read (no choices); an OpenAIError, so the
    agent loop handles it like any failed model call."""


def _tool_reply(resp: Any) -> ToolReply:
    if not getattr(resp, "choices", None):
        raise MalformedReply("response has no choices")
    msg = resp.choices[0].message
    calls = tuple(
        ToolCall(c.id, c.function.name, c.function.arguments or "")
        for c in (msg.tool_calls or ())
        if getattr(c, "function", None) is not None
    )
    u = getattr(resp, "usage", None)
    details = getattr(u, "prompt_tokens_details", None) if u is not None else None
    return ToolReply(
        content=msg.content,
        tool_calls=calls,
        prompt_tokens=(u.prompt_tokens or 0) if u is not None else 0,
        completion_tokens=(u.completion_tokens or 0) if u is not None else 0,
        cached_tokens=(getattr(details, "cached_tokens", None) or 0),
    )


class LLMConfigError(RuntimeError):
    """Required Azure OpenAI environment variables are missing."""


class AzureChat:
    """Chat over an Azure OpenAI deployment, temperature 0."""

    def __init__(self, deployment: str) -> None:
        missing = [k for k in _ENV_VARS if not os.environ.get(k)]
        if missing:
            raise LLMConfigError("missing environment variables: " + ", ".join(missing))
        self.name = deployment
        # running totals for run records (cost); Azure bills by these tokens
        self.usage = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0}
        # looked up at call time so tests can patch openai.AzureOpenAI
        self._client = openai.AzureOpenAI(
            azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
            api_key=os.environ["AZURE_OPENAI_API_KEY"],
            api_version=os.environ["AZURE_OPENAI_API_VERSION"],
            timeout=60,  # SDK default 600 s would hold an API worker through a stall
            max_retries=1,
        )

    def __repr__(self) -> str:
        return f"AzureChat(deployment={self.name!r})"

    def chat(self, messages: list[dict[str, str]]) -> str:
        msgs: Any = messages  # SDK wants its TypedDict union; plain dicts are valid
        resp = self._client.chat.completions.create(
            model=self.name, messages=msgs, temperature=0
        )
        self.usage["calls"] += 1
        if (u := getattr(resp, "usage", None)) is not None:
            self.usage["prompt_tokens"] += u.prompt_tokens or 0
            self.usage["completion_tokens"] += u.completion_tokens or 0
        return resp.choices[0].message.content or ""

    def chat_tools(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        *,
        tool_choice: str | dict[str, Any] = "auto",
        timeout: float,
    ) -> ToolReply:
        """One tool-calling turn. No SDK retry: the agent loop retries itself
        within its time budget (plan m9a step 4)."""
        msgs: Any = messages
        kwargs: Any = {"tools": tools, "tool_choice": tool_choice}
        client = self._client.with_options(timeout=timeout, max_retries=0)
        resp = client.chat.completions.create(
            model=self.name, messages=msgs, temperature=0, **kwargs
        )
        reply = _tool_reply(resp)
        self.usage["calls"] += 1
        self.usage["prompt_tokens"] += reply.prompt_tokens
        self.usage["completion_tokens"] += reply.completion_tokens
        return reply

    def stream(self, messages: list[dict[str, str]]) -> Iterator[str]:
        """The reply in pieces as the model writes it (SSE, plan M6a step 4)."""
        msgs: Any = messages
        chunks = self._client.chat.completions.create(
            model=self.name,
            messages=msgs,
            temperature=0,
            stream=True,
            stream_options={"include_usage": True},  # last chunk: usage only
        )
        self.usage["calls"] += 1
        try:
            for chunk in chunks:
                if (u := getattr(chunk, "usage", None)) is not None:
                    self.usage["prompt_tokens"] += u.prompt_tokens or 0
                    self.usage["completion_tokens"] += u.completion_tokens or 0
                if not chunk.choices:
                    continue
                if chunk.choices[0].finish_reason == "content_filter":
                    raise RuntimeError("answer cut by the content filter")
                if piece := chunk.choices[0].delta.content:
                    yield piece
        finally:  # a consumer that stops early closes the HTTP stream too
            chunks.close()


class CachedChat:
    """Replies of a temperature-0 model, stored by (model, messages): an eval
    rerun pays only for prompts that changed (plan m8-rule-sanction-and-backlog
    A1). `usage` stays the inner model's, so it counts billed calls only."""

    def __init__(self, inner: ChatModel, path: Path) -> None:
        self.inner = inner
        self.name = inner.name
        self.usage = getattr(inner, "usage", None)
        self.hits = 0
        self.path = path
        self._cache: dict[str, str] = (
            json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        )

    def chat(self, messages: list[dict[str, str]]) -> str:
        blob = json.dumps([self.name, messages], ensure_ascii=False, sort_keys=True)
        key = hashlib.sha256(blob.encode("utf-8")).hexdigest()
        if key in self._cache:
            self.hits += 1
            return self._cache[key]
        reply = self._cache[key] = self.inner.chat(messages)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(f"{self.path.name}.{uuid.uuid4().hex}.tmp")
        tmp.write_text(json.dumps(self._cache, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)  # atomic: a killed run never leaves half a cache
        return reply


class CachedToolChat:
    """Tool-calling replies stored by (model, repeat, messages, tools, tool
    choice): an eval rerun pays only for changed prompts, and each `repeat`
    index has its own entries, so pass^3 measures three runs, not one (plan
    m9a step 6). The timeout is not in the key. `usage` stays the inner
    model's, so it counts billed calls only."""

    def __init__(self, inner: ToolChatModel, path: Path, repeat: int = 0) -> None:
        self.inner = inner
        self.name = inner.name
        self.usage = getattr(inner, "usage", None)
        self.repeat = repeat
        self.hits = 0
        self.path = path
        self._cache: dict[str, dict[str, Any]] = (
            json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        )

    def chat_tools(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        *,
        tool_choice: str | dict[str, Any] = "auto",
        timeout: float,
    ) -> ToolReply:
        blob = json.dumps(
            [self.name, self.repeat, messages, tools, tool_choice],
            ensure_ascii=False,
            sort_keys=True,
        )
        key = hashlib.sha256(blob.encode("utf-8")).hexdigest()
        if key in self._cache:
            self.hits += 1
            return _reply_from(self._cache[key])
        reply = self.inner.chat_tools(
            messages, tools, tool_choice=tool_choice, timeout=timeout
        )
        self._cache[key] = _reply_to(reply)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(f"{self.path.name}.{uuid.uuid4().hex}.tmp")
        tmp.write_text(json.dumps(self._cache, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)  # atomic, as CachedChat
        return reply


def _reply_to(reply: ToolReply) -> dict[str, Any]:
    return {
        "content": reply.content,
        "tool_calls": [[c.id, c.name, c.arguments] for c in reply.tool_calls],
        "prompt_tokens": reply.prompt_tokens,
        "completion_tokens": reply.completion_tokens,
        "cached_tokens": reply.cached_tokens,
    }


def _reply_from(d: dict[str, Any]) -> ToolReply:
    return ToolReply(
        content=d["content"],
        tool_calls=tuple(ToolCall(i, n, a) for i, n, a in d["tool_calls"]),
        prompt_tokens=d["prompt_tokens"],
        completion_tokens=d["completion_tokens"],
        cached_tokens=d["cached_tokens"],
    )


class FakeChat:
    """Deterministic chat for tests: records each call, replies via `reply`."""

    def __init__(
        self, reply: Callable[[list[dict[str, str]]], str], name: str = "fake"
    ) -> None:
        self.name = name
        self.reply = reply
        self.calls: list[list[dict[str, str]]] = []

    def chat(self, messages: list[dict[str, str]]) -> str:
        self.calls.append(messages)
        return self.reply(messages)


@dataclass(frozen=True)
class FakeToolCall:
    messages: list[dict[str, Any]]
    tools: list[dict[str, Any]]
    tool_choice: str | dict[str, Any]
    timeout: float


ScriptItem = ToolReply | Exception | Callable[[list[dict[str, Any]]], ToolReply]


class FakeToolChat:
    """Scripted tool-calling model for tests: each call takes the next item, a
    reply, an exception to raise, or a function of the messages (so a reply can
    use the ids a tool returned)."""

    def __init__(self, script: Sequence[ScriptItem], name: str = "fake") -> None:
        self.name = name
        self.script = list(script)
        self.calls: list[FakeToolCall] = []

    def chat_tools(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        *,
        tool_choice: str | dict[str, Any] = "auto",
        timeout: float,
    ) -> ToolReply:
        n = len(self.calls)
        # a snapshot: the loop keeps appending to its own list
        self.calls.append(FakeToolCall(list(messages), tools, tool_choice, timeout))
        assert n < len(self.script), f"FakeToolChat: no reply scripted for call {n + 1}"
        item = self.script[n]
        if isinstance(item, Exception):
            raise item
        if isinstance(item, ToolReply):
            return item
        return item(list(messages))
