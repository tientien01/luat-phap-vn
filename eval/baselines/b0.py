"""B0: closed-book LLM, no retrieval (SPEC §11.3)."""

from datetime import date

from eval.baselines import Answer
from eval.baselines.prompt import messages
from eval.schema import Sample
from luatgt.llm import ChatModel


class B0:
    name = "B0"

    def __init__(self, chat: ChatModel) -> None:
        self.chat = chat

    def answer(self, sample: Sample, current: date) -> Answer:
        return Answer(self.chat.chat(messages(sample.question, current)), ())
