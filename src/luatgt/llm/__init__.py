"""LLM provider abstraction (SPEC §8.1): Azure OpenAI chat and a test fake."""

import os
from collections.abc import Callable, Iterator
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
