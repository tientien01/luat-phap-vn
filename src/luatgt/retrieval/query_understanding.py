"""Query understanding (SPEC §7.2 step 1): one chat call returns the intent,
the vehicle type and a rewritten query as JSON. The date stays with the rule
parser in `temporal.py` (plan M5 Decisions)."""

import json
from dataclasses import dataclass
from typing import Any

from luatgt.llm import ChatModel

INTENTS = (
    "fine_lookup",
    "multi_violation",
    "compare_over_time",
    "rule_question",
    "out_of_scope",
)
COMPARE = "compare_over_time"
ROUTED = frozenset({"multi_violation", COMPARE})  # to the agent (§17.2)
VEHICLE_TYPES = ("car", "motorbike", "tractor", "bicycle", "pedestrian")
PROMPT_VERSION = "qu-v2"

SYSTEM = (
    "Bạn phân tích câu hỏi về pháp luật giao thông đường bộ Việt Nam. "
    "Chỉ trả về một đối tượng JSON, không giải thích, với các khóa:\n"
    '- "intent": "fine_lookup" (hỏi mức phạt, trừ điểm, tước bằng của một hành vi, '
    "kể cả tại một ngày trong quá khứ), "
    '"multi_violation" (người hỏi phạm từ hai hành vi vi phạm riêng biệt trở lên '
    "cùng lúc và hỏi mức phạt hoặc tổng tiền phạt; một hành vi được mô tả bằng "
    'nhiều vế nối bởi "hoặc" vẫn là một hành vi), '
    '"compare_over_time" (hỏi mức phạt thay đổi thế nào, so sánh giữa các thời kỳ '
    "hoặc các nghị định; chỉ nêu một ngày vi phạm thì không phải so sánh), "
    '"rule_question" (hỏi quy tắc, nghĩa vụ, điều kiện, giấy phép lái xe), '
    '"out_of_scope" (không thuộc giao thông đường bộ);\n'
    '- "vehicle_type": "car" (ô tô), "motorbike" (xe máy, mô tô, xe gắn máy), '
    '"tractor" (máy kéo, xe máy chuyên dùng), "bicycle" (xe đạp, xe thô sơ), '
    '"pedestrian" (người đi bộ) hoặc null nếu câu hỏi không nêu;\n'
    '- "rewritten_query": câu hỏi viết lại bằng thuật ngữ pháp lý, '
    'ví dụ "vượt đèn đỏ" → "không chấp hành hiệu lệnh của đèn tín hiệu giao thông".'
)


@dataclass(frozen=True)
class Query:
    intent: str
    vehicle_type: str | None
    rewritten_query: str


def messages(question: str) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": question},
    ]


def parse(reply: str, question: str) -> Query:
    """Tolerant: anything unreadable falls back to an in-scope question."""
    start, end = reply.find("{"), reply.rfind("}")
    data: Any = None
    if 0 <= start < end:
        try:
            data = json.loads(reply[start : end + 1])
        except json.JSONDecodeError:
            data = None
    if not isinstance(data, dict) or data.get("intent") not in INTENTS:
        data = {}  # an unreadable reply is trusted for nothing
    intent = data.get("intent")
    vehicle = data.get("vehicle_type")
    rewritten = data.get("rewritten_query")
    return Query(
        intent if intent in INTENTS else "rule_question",
        vehicle if vehicle in VEHICLE_TYPES else None,
        rewritten.strip()
        if isinstance(rewritten, str) and rewritten.strip()
        else question,
    )


def understand(chat: ChatModel, question: str) -> Query:
    return parse(chat.chat(messages(question)), question)
