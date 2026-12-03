"""LLM layer tests: Azure config, call parameters, FakeChat (plan M3 step 4).

No network: `openai.AzureOpenAI` is replaced by a fake; real .env files are
never read (environment set with monkeypatch only)."""

import sys
from types import SimpleNamespace
from typing import Any, ClassVar

import openai
import pytest

# isort: split
from luatgt.llm import AzureChat, FakeChat, LLMConfigError

ENV = {
    "AZURE_OPENAI_ENDPOINT": "https://unit-test.openai.azure.com/",
    "AZURE_OPENAI_API_KEY": "sk-unit-test-secret-123",
    "AZURE_OPENAI_API_VERSION": "2024-10-21",
}
MESSAGES = [
    {"role": "system", "content": "Trả lời bằng tiếng Việt."},
    {"role": "user", "content": "Vượt đèn đỏ bị phạt bao nhiêu?"},
]


class FakeAzureOpenAI:
    instances: ClassVar[list["FakeAzureOpenAI"]] = []

    def __init__(self, **kwargs: Any) -> None:
        self.init_kwargs = kwargs
        self.create_kwargs: list[dict[str, Any]] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))
        FakeAzureOpenAI.instances.append(self)

    def _create(self, **kwargs: Any) -> Any:
        self.create_kwargs.append(kwargs)
        message = SimpleNamespace(content="Phạt tiền 800.000 đồng")
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch) -> None:
    for k, v in ENV.items():
        monkeypatch.setenv(k, v)


@pytest.fixture
def fake_openai(monkeypatch: pytest.MonkeyPatch) -> type[FakeAzureOpenAI]:
    FakeAzureOpenAI.instances = []
    monkeypatch.setattr(openai, "AzureOpenAI", FakeAzureOpenAI)
    # also cover `from openai import AzureOpenAI` inside luatgt.llm modules
    for name, mod in list(sys.modules.items()):
        if name.startswith("luatgt.llm") and hasattr(mod, "AzureOpenAI"):
            monkeypatch.setattr(mod, "AzureOpenAI", FakeAzureOpenAI)
    return FakeAzureOpenAI


def test_llm_config_error_is_runtime_error() -> None:
    assert issubclass(LLMConfigError, RuntimeError)


def test_config_error_names_each_missing_variable(
    monkeypatch: pytest.MonkeyPatch, fake_openai: type[FakeAzureOpenAI]
) -> None:
    for k in ENV:
        monkeypatch.delenv(k, raising=False)
    with pytest.raises(LLMConfigError) as exc:
        AzureChat("gpt-test")
    for k in ENV:
        assert k in str(exc.value)


@pytest.mark.parametrize("missing", list(ENV))
def test_config_error_names_only_the_missing_variable(
    monkeypatch: pytest.MonkeyPatch,
    env: None,
    fake_openai: type[FakeAzureOpenAI],
    missing: str,
) -> None:
    monkeypatch.delenv(missing)
    with pytest.raises(LLMConfigError) as exc:
        AzureChat("gpt-test")
    msg = str(exc.value)
    assert missing in msg
    for k, v in ENV.items():
        assert v not in msg
        if k != missing:
            assert k not in msg


def test_azure_chat_passes_deployment_and_temperature_zero(
    env: None, fake_openai: type[FakeAzureOpenAI]
) -> None:
    chat = AzureChat("gpt-test")
    assert chat.name == "gpt-test"
    assert chat.chat(MESSAGES) == "Phạt tiền 800.000 đồng"
    (client,) = fake_openai.instances
    assert set(ENV.values()) <= set(client.init_kwargs.values())
    (call,) = client.create_kwargs
    assert call["model"] == "gpt-test"
    assert call["temperature"] == 0
    assert call["messages"] == MESSAGES
    # the fake response has no `usage`: counted as a call, zero tokens
    assert chat.usage == {"calls": 1, "prompt_tokens": 0, "completion_tokens": 0}


def test_azure_chat_sums_token_usage(
    env: None, fake_openai: type[FakeAzureOpenAI]
) -> None:
    chat = AzureChat("gpt-test")
    reply = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="ok"))],
        usage=SimpleNamespace(prompt_tokens=120, completion_tokens=30),
    )
    (client,) = fake_openai.instances
    client.chat = SimpleNamespace(completions=SimpleNamespace(create=lambda **_: reply))
    chat.chat(MESSAGES)
    chat.chat(MESSAGES)
    assert chat.usage == {"calls": 2, "prompt_tokens": 240, "completion_tokens": 60}


def test_key_not_in_repr(env: None, fake_openai: type[FakeAzureOpenAI]) -> None:
    chat = AzureChat("gpt-test")
    assert ENV["AZURE_OPENAI_API_KEY"] not in repr(chat)


def test_fake_chat_records_calls_and_returns_reply() -> None:
    fake = FakeChat(lambda msgs: "echo: " + msgs[-1]["content"])
    assert fake.name == "fake"
    assert fake.chat(MESSAGES) == "echo: Vượt đèn đỏ bị phạt bao nhiêu?"
    assert fake.chat(MESSAGES[:1]) == "echo: Trả lời bằng tiếng Việt."
    assert fake.calls == [MESSAGES, MESSAGES[:1]]


def test_fake_chat_custom_name() -> None:
    assert FakeChat(lambda msgs: "", name="stub").name == "stub"
