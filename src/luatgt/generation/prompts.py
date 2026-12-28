"""The answer prompt B0, B1 and E share (SPEC §11.3, plan M3 step 8)."""

from collections.abc import Sequence
from datetime import date

from luatgt.generation import Passage
from luatgt.generation.accident import counted_twice
from luatgt.generation.citations import REFUSAL
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import doc_label

PROMPT_VERSION = "answer-v2"
# the structured block E6+ adds (plan M5 step 4); v2: who a record applies to, and
# which Clause replaces which after an accident
RECORDS_VERSION = "records-v2"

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


VEHICLES = {
    "car": "xe ô tô",
    "motorbike": "xe mô tô, xe gắn máy",
    "tractor": "máy kéo, xe máy chuyên dùng",
    "bicycle": "xe đạp, xe thô sơ",
    "pedestrian": "người đi bộ",
}


def cite(pid: str) -> str:
    """ "168/2024/NĐ-CP#D7.K7.c" → "điểm c khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP"."""
    doc, _, path = pid.partition("#")
    units = path.split(".")
    words = [f"Điều {units[0][1:]}"]
    if len(units) > 1:
        words.insert(0, f"khoản {units[1][1:]}")
    if len(units) > 2:
        words.insert(0, f"điểm {units[2]}")
    return " ".join([*words, doc_label(doc)])


def _vnd(n: int) -> str:
    return f"{n:,}".replace(",", ".") + " đồng"


def render_records(records: Sequence[Violation]) -> str:
    lines = ["Bản ghi mức phạt trích từ văn bản (dùng để đối chiếu con số):"]
    for r in records:
        bits = [VEHICLES.get(r.vehicle_type or "", "mọi đối tượng")]
        if r.applies_to:
            bits.append(f"áp dụng với {r.applies_to}")
        if r.fine_min is not None and r.fine_max is not None:
            bits.append(f"phạt tiền từ {_vnd(r.fine_min)} đến {_vnd(r.fine_max)}")
        elif r.org_fine_min is None:
            bits.append("phạt cảnh cáo")
        if r.org_fine_min is not None and r.org_fine_max is not None:
            bits.append(
                f"tổ chức: phạt tiền từ {_vnd(r.org_fine_min)} đến {_vnd(r.org_fine_max)}"
            )
        if r.suspension_min_months is not None:
            bits.append(
                "tước quyền sử dụng giấy phép lái xe từ "
                f"{r.suspension_min_months} tháng đến {r.suspension_max_months} tháng"
            )
        if r.points_deducted is not None:
            bits.append(f"trừ {r.points_deducted} điểm giấy phép lái xe")
        until = f"{r.valid_to:%d/%m/%Y}" if r.valid_to else "nay"
        lines.append(
            f"- {cite(r.provision_id)} (hiệu lực {r.valid_from:%d/%m/%Y}–{until}): "
            + "; ".join(bits)
        )
    lines += [
        f"- Khi gây tai nạn, {cite(g.provision_id)} thay cho {cite(b.provision_id)}: "
        "chỉ áp dụng mức nặng hơn, không cộng hai mức."
        for b, g in counted_twice(records)
    ]
    return "\n".join(lines)


def messages(
    question: str,
    current: date,
    passages: Sequence[Passage] = (),
    records: Sequence[Violation] = (),
    as_of: date | None = None,
    on: date | None = None,
) -> list[dict[str, str]]:
    parts = [f"Hôm nay là ngày {current:%d/%m/%Y}."]
    if on is not None:  # a past day the question names (plan m8 A2)
        parts.append(f"Thời điểm áp dụng: {on:%d/%m/%Y}")
    if as_of is not None:  # the API's date picker beats a date in the question
        parts.append(
            f"Áp dụng quy định có hiệu lực vào ngày {as_of:%d/%m/%Y} "
            "(ngày người hỏi chọn), kể cả khi câu hỏi nêu ngày khác."
        )
    parts += [f"[{i}] ({p.document_id})\n{p.text}" for i, p in enumerate(passages, 1)]
    if records:
        parts.append(render_records(records))
    parts.append(question)
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": "\n\n".join(parts)},
    ]
