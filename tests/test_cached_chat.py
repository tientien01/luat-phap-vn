"""A1 (plan m8-rule-sanction-and-backlog): eval reruns pay only for new prompts."""

from pathlib import Path

from luatgt.llm import CachedChat, FakeChat

ASK = [{"role": "user", "content": "Vượt đèn đỏ phạt bao nhiêu?"}]
OTHER = [{"role": "user", "content": "Không đội mũ bảo hiểm phạt bao nhiêu?"}]


def test_same_prompt_is_answered_once_and_survives_a_restart(tmp_path: Path) -> None:
    path = tmp_path / "chat-cache.json"
    inner = FakeChat(lambda m: "đáp " + m[0]["content"])
    chat = CachedChat(inner, path)
    assert chat.chat(ASK) == chat.chat(ASK) == "đáp " + ASK[0]["content"]
    assert len(inner.calls) == 1 and chat.hits == 1

    fresh = FakeChat(lambda _: "never called")
    assert CachedChat(fresh, path).chat(ASK) == "đáp " + ASK[0]["content"]
    assert fresh.calls == []


def test_changed_prompt_or_model_calls_the_model(tmp_path: Path) -> None:
    path = tmp_path / "chat-cache.json"
    inner = FakeChat(lambda m: m[0]["content"])
    chat = CachedChat(inner, path)
    chat.chat(ASK)
    chat.chat(OTHER)
    assert len(inner.calls) == 2

    other_model = FakeChat(lambda _: "khác", name="other")
    assert CachedChat(other_model, path).chat(ASK) == "khác"


def test_usage_is_the_inner_models(tmp_path: Path) -> None:
    inner = FakeChat(lambda _: "x")
    inner.usage = {"calls": 0}  # type: ignore[attr-defined]
    assert CachedChat(inner, tmp_path / "c.json").usage is inner.usage  # type: ignore[attr-defined]
    assert CachedChat(FakeChat(lambda _: "x"), tmp_path / "d.json").usage is None
