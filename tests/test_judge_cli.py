"""A3 context rebuild and judge CLI with a fake judge (no network)."""

import json
from datetime import date
from pathlib import Path

import pytest

from eval.baselines import Passage
from eval.judge import main, pick_passages, score
from eval.schema import load_samples
from luatgt.llm import FakeChat

OLD = Passage("cũ: phạt 1 triệu", "100/2019/NĐ-CP", ("x#D1",), date(2020, 1, 1), date(2025, 1, 1))  # fmt: skip
NEW = Passage("mới: phạt 4 triệu", "168/2024/NĐ-CP", ("x#D1",), date(2025, 1, 1), None)  # fmt: skip
B1 = Passage("văn bản gốc", "36/2024/QH15", ("y#D2", "y#D2.K1"))
POOL = [OLD, NEW, B1]
# one reply serves every DeepEval faithfulness prompt (truths, claims, verdicts)
REPLY = json.dumps(
    {"truths": ["t"], "claims": ["a", "b"],
     "verdicts": [{"verdict": "yes"}, {"verdict": "no"}]}
)  # fmt: skip


def test_pick_prefers_version_valid_at_as_of() -> None:
    assert pick_passages([["x#D1"]], POOL, date(2024, 6, 1), 5) == [OLD]
    assert pick_passages([["x#D1"]], POOL, date(2025, 6, 1), 5) == [NEW]


def test_pick_repeated_ids_take_the_other_version_and_k_cuts() -> None:
    got = pick_passages([["x#D1"], ["x#D1"], ["y#D2", "y#D2.K1"]], POOL, date(2025, 6, 1), 2)  # fmt: skip
    assert got == [NEW, OLD]


def test_pick_unknown_ids_fail_loudly() -> None:
    with pytest.raises(KeyError):
        pick_passages([["z#D9"]], POOL, date(2025, 6, 1), 5)


SAMPLES = [
    {"id": f"{g}1", "question": f"Câu hỏi {g}?", "as_of": "2025-06-01",
     "gold_provision_ids": [] if g == "E" else ["x#D1"], "gold_answer": "4 triệu",
     "category": g, "vehicle_type": None, "split": "test", "style": "legal"}
    for g in "ABCDE"
]  # fmt: skip


def _run(tmp_path: Path, refuse_e: bool = True) -> Path:
    data = tmp_path / "ds.jsonl"
    data.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in SAMPLES), "utf-8")  # fmt: skip
    folder = tmp_path / "E3-test-x"
    folder.mkdir()
    run = {"run_id": "E3-test-x", "config": "E3", "dataset": data.as_posix(),
           "k_context": 5, "current": "2026-12-02", "corpus_sha256": "?"}  # fmt: skip
    (folder / "run.json").write_text(json.dumps(run), "utf-8")
    refusal = "Tôi không tìm thấy quy định phù hợp để trả lời câu hỏi này."
    rows = [
        {"id": s["id"], "category": s["category"], "retrieved": [["x#D1"]],
         "answer": refusal if s["category"] == "E" and refuse_e
         else "Tính đến 01/06/2025 phạt 4 triệu."}
        for s in SAMPLES
    ]  # fmt: skip
    (folder / "results.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8"
    )
    return folder


def test_score_rebuilds_prompt_context_and_skips_refusal(tmp_path: Path) -> None:
    from eval.judge import Judge, is_refusal

    folder = _run(tmp_path)
    run = json.loads((folder / "run.json").read_text("utf-8"))
    rows = [json.loads(x) for x in (folder / "results.jsonl").read_text("utf-8").splitlines()]  # fmt: skip
    samples = {s.id: s for s in load_samples(Path(run["dataset"]))}
    chat = FakeChat(lambda m: REPLY)
    out = score(samples["A1"], rows[0], run, POOL, Judge(chat))
    assert out["faithfulness"] == 0.5 and out["states_as_of"] is True
    # the judge read the passage valid at as_of, inside the answer prompt
    prompts = " ".join(m["content"] for call in chat.calls for m in call)
    assert "mới: phạt 4 triệu" in prompts and "cũ: phạt" not in prompts
    assert "Hôm nay là ngày 02/12/2026." in prompts
    assert is_refusal(rows[4]["answer"])
    n = len(chat.calls)
    e = score(samples["E1"], rows[4], run, POOL, Judge(chat))
    assert e["faithfulness"] is None and e["states_as_of"] is None
    assert len(chat.calls) == n  # a refusal costs no judge call


def test_run_mode_writes_judge_files(tmp_path: Path) -> None:
    folder = _run(tmp_path)
    chat = FakeChat(lambda m: REPLY)
    assert main([str(folder), "--root", str(tmp_path)], chat, lambda c, r: POOL) == 0
    rows = [json.loads(x) for x in (folder / "judge.jsonl").read_text("utf-8").splitlines()]  # fmt: skip
    assert [r["faithfulness"] for r in rows] == [0.5] * 4 + [None]
    summary = json.loads((folder / "judge-summary.json").read_text("utf-8"))
    assert summary["judge_deployment"] == "fake" and summary["deepeval"]
    assert summary["groups"]["all"]["faithfulness"]["n"] == 4
    assert summary["groups"]["E"]["faithfulness"]["point"] is None


def test_calibration_sheet_then_agreement(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    folder = _run(tmp_path, refuse_e=False)
    sheet, judged = tmp_path / "sheet.md", tmp_path / "judge.jsonl"
    argv = [str(folder), "--root", str(tmp_path), "--calibration", "5",
            "--sheet", str(sheet), "--sheet-judge", str(judged)]  # fmt: skip
    assert main(argv, FakeChat(lambda m: REPLY), lambda c, r: POOL) == 0
    text = sheet.read_text("utf-8")
    assert text.count("human: faithful yes/no") == 5
    assert "0.5" not in text  # the judge's verdict stays out of the sheet
    assert len(judged.read_text("utf-8").splitlines()) == 5
    # judge says faithful (0.5 >= threshold) everywhere; human says yes 4, no 1
    sheet.write_text(
        text.replace("faithful yes/no", "faithful yes", 4).replace("faithful yes/no", "faithful no"),
        "utf-8",
    )  # fmt: skip
    capsys.readouterr()
    assert (
        main(["--agreement", "--sheet", str(sheet), "--sheet-judge", str(judged)]) == 0
    )
    assert "5/5 graded; agreement 0.800" in capsys.readouterr().out
