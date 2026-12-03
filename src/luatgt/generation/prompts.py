"""The answer prompt B0, B1 and E share (SPEC §11.3, plan M3 step 8)."""

from collections.abc import Sequence
from datetime import date

from luatgt.generation import Passage
from luatgt.generation.citations import REFUSAL

PROMPT_VERSION = "answer-v1"

SYSTEM = (
    "Bạn là trợ lý trả lời câu hỏi về pháp luật giao thông đường bộ Việt Nam. "
    "Trả lời ngắn gọn, chính xác bằng tiếng Việt, áp dụng quy định có hiệu lực "
    "vào thời điểm câu hỏi đề cập (nếu không nêu thì là ngày hôm nay). "
    "Trích dẫn mọi điều khoản đã dùng theo đúng dạng "
    '"điểm <x> khoản <y> Điều <z> <Nghị định|Luật> <số hiệu>", ví dụ '
    '"điểm a khoản 2 Điều 7 Nghị định 168/2024/NĐ-CP" hoặc '
    '"khoản 1 Điều 9 Luật 36/2024/QH15" (bỏ điểm hoặc khoản nếu không có). '
    "Nếu câu hỏi nằm ngoài pháp luật giao thông đường bộ hoặc không có quy định "
    f'nào làm căn cứ trả lời, chỉ trả lời đúng: "{REFUSAL}".'
)


def messages(
    question: str, current: date, passages: Sequence[Passage] = ()
) -> list[dict[str, str]]:
    parts = [f"Hôm nay là ngày {current:%d/%m/%Y}."]
    parts += [f"[{i}] ({p.document_id})\n{p.text}" for i, p in enumerate(passages, 1)]
    parts.append(question)
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": "\n\n".join(parts)},
    ]
