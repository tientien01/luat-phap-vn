"""A3 prompt rebuild and judge CLI with a fake judge (no network)."""

import json
from datetime import date
from pathlib import Path

import pytest

from eval.baselines import Passage
from eval.judge import (
    CORPUS,
    PROMPT_VERSION,
    Judge,
    Unrebuildable,
    _index,
    b1_context,
    e_context,
    judge_one,
    main,
    parse_claims,
    pick,
    read_sheet,
    score,
    summarize,
    vn_faithfulness,
)
from eval.run_eval import _corpus_sha256
from eval.schema import load_samples
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeChat

PID = "168/2024/NĐ-CP#D7.K1.a"
OLD = Chunk("c1", "cũ: phạt 1 triệu", "100/2019/NĐ-CP", (PID,), date(2020, 1, 1), date(2025, 1, 1))  # fmt: skip
NEW = Chunk("c2", "mới: phạt 4 triệu", "168/2024/NĐ-CP", (PID,), date(2025, 1, 1), None)  # fmt: skip
CHUNKS = [OLD, NEW]
RECORD = Violation(
    PID, "168/2024/NĐ-CP", "car", "vượt đèn đỏ", 4_000_000, 6_000_000,
    None, None, None, (), (PID,), date(2025, 1, 1), None,
)  # fmt: skip
RECORD_LINE = "phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng"
# one reply serves every DeepEval faithfulness prompt (truths, claims, verdicts)
REPLY = json.dumps(
    {"truths": ["t"], "claims": ["a", "b"],
     "verdicts": [{"verdict": "yes"}, {"verdict": "no"}]}
)  # fmt: skip
SAMPLES = [
    {"id": f"{g}1", "question": f"Câu hỏi {g}?", "as_of": "2026-12-02",
     "gold_provision_ids": [] if g == "E" else [PID], "gold_answer": "4 triệu",
     "category": g, "vehicle_type": None, "split": "test", "style": "legal"}
    for g in "ABCDE"
]  # fmt: skip


def test_pick_takes_the_version_in_the_period() -> None:
    by_ids = _index(CHUNKS)
    assert pick([[PID]], by_ids, 5, (date(2024, 6, 1),) * 2) == [OLD]
    assert pick([[PID]], by_ids, 5, (date(2025, 6, 1),) * 2) == [NEW]


def test_pick_ambiguous_or_unknown_ids_raise() -> None:
    by_ids = _index(CHUNKS)
    with pytest.raises(Unrebuildable):  # both versions meet the period
        pick([[PID]], by_ids, 5, (date(2024, 1, 1), date(2026, 1, 1)))
    with pytest.raises(Unrebuildable):
        pick([["z#D9"]], by_ids, 5, None)


def test_b1_context_is_the_b1_prompt() -> None:
    run = {"k_context": 1, "current": "2026-12-02", "prompt_version": "answer-v1"}
    p = Passage("văn bản gốc", "36/2024/QH15", ("y#D2",))
    s = load_samples_from([SAMPLES[0]])["A1"]
    text = b1_context(run, [p])(s, {"retrieved": [["y#D2"], ["y#D2"]]})
    assert text.startswith("Hôm nay là ngày 02/12/2026.")
    assert "[1] (36/2024/QH15)\nvăn bản gốc" in text and "[2]" not in text


def load_samples_from(rows: list[dict]) -> dict:
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "ds.jsonl"
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")  # fmt: skip
        return {s.id: s for s in load_samples(path)}


def test_e6_context_holds_the_record_lines() -> None:
    # E6+: the judge sees the violation records the run's prompt carried
    run = {"config": "E6", "lookup": "context", "k_context": 5, "current": "2026-12-02", "prompt_version": "answer-v1"}  # fmt: skip
    s = load_samples_from([SAMPLES[0]])["A1"]
    build = e_context(run, CHUNKS, {}, [RECORD])
    row = {"retrieved": [[PID]], "info": {"records": 1}, "answer": "Phạt 4 triệu."}
    chat = FakeChat(lambda m: REPLY)
    out = score(s, row, {"run_id": "r"}, build, Judge(chat))
    assert out["faithfulness"] == 0.5
    prompts = " ".join(m["content"] for call in chat.calls for m in call)
    assert "Bản ghi mức phạt" in prompts and RECORD_LINE in prompts
    assert "mới: phạt 4 triệu" in prompts and "cũ: phạt" not in prompts
    # a record count other than the run's: skipped, no judge call
    n = len(chat.calls)
    bad = score(s, {**row, "info": {"records": 2}}, {"run_id": "r"}, build, Judge(chat))  # fmt: skip
    assert bad["faithfulness"] is None and "records" in bad["skipped"]
    assert len(chat.calls) == n


def test_the_favorable_note_is_not_judged() -> None:
    # A9 appends NOTE after generation; it is not in the prompt's context
    from luatgt.generation.favorable import NOTE

    run = {"config": "E6", "lookup": "context", "k_context": 5, "current": "2026-12-02", "prompt_version": "answer-v1"}  # fmt: skip
    s = load_samples_from([SAMPLES[0]])["A1"]
    build = e_context(run, CHUNKS, {}, [RECORD])
    row = {"retrieved": [[PID]], "info": {"records": 1}, "answer": "Phạt 4 triệu.\n\n" + NOTE}  # fmt: skip
    chat = FakeChat(lambda m: REPLY)
    score(s, row, {"run_id": "r"}, build, Judge(chat))
    assert NOTE not in " ".join(m["content"] for call in chat.calls for m in call)


def test_e3_context_has_no_records_and_query_lookup_refuses() -> None:
    s = load_samples_from([SAMPLES[0]])["A1"]
    run = {"config": "E3", "k_context": 5, "current": "2026-12-02", "prompt_version": "answer-v1"}  # fmt: skip
    text = e_context(run, CHUNKS, {}, [RECORD])(s, {"retrieved": [[PID]]})
    assert RECORD_LINE not in text and "mới: phạt 4 triệu" in text
    with pytest.raises(Unrebuildable):
        e_context({**run, "config": "E6", "lookup": "query"}, CHUNKS, {}, [RECORD])


def _run(tmp_path: Path, refuse_e: bool = True, sha: str | None = None) -> Path:
    data = tmp_path / "ds.jsonl"
    data.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in SAMPLES), "utf-8")  # fmt: skip
    folder = tmp_path / "E3-test-x"
    folder.mkdir()
    run = {"run_id": "E3-test-x", "config": "E3", "dataset": data.as_posix(),
           "k_context": 5, "current": "2026-12-02", "prompt_version": "answer-v1",
           "corpus_sha256": sha or _corpus_sha256(tmp_path / CORPUS)}  # fmt: skip
    (folder / "run.json").write_text(json.dumps(run), "utf-8")
    refusal = "KHÔNG TÌM THẤY QUY ĐỊNH"
    rows = [
        {"id": s["id"], "category": s["category"], "retrieved": [[PID]],
         "answer": refusal if s["category"] == "E" and refuse_e
         else "Tính đến 02/12/2026 phạt 4 triệu."}
        for s in SAMPLES
    ]  # fmt: skip
    (folder / "results.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8"
    )
    return folder


def _contexts(run: dict, root: Path):  # type: ignore[no-untyped-def]
    return e_context(run, CHUNKS, {}, None)


def test_run_mode_writes_judge_files(tmp_path: Path) -> None:
    folder = _run(tmp_path)
    chat = FakeChat(lambda m: REPLY)
    assert main([str(folder), "--root", str(tmp_path)], chat, _contexts) == 0
    rows = [json.loads(x) for x in (folder / "judge.jsonl").read_text("utf-8").splitlines()]  # fmt: skip
    assert [r["faithfulness"] for r in rows] == [0.5] * 4 + [None]
    assert rows[0]["states_as_of"] is True and rows[4]["states_as_of"] is None
    summary = json.loads((folder / "judge-summary.json").read_text("utf-8"))
    assert summary["judge_deployment"] == "fake" and summary["deepeval"]
    assert summary["corpus_drift"] == []
    assert summary["groups"]["all"]["faithfulness"]["n"] == 4
    assert summary["groups"]["E"]["faithfulness"]["point"] is None


def test_corpus_drift_is_an_error_unless_allowed(tmp_path: Path) -> None:
    folder = _run(tmp_path, sha="not-this-corpus")
    chat = FakeChat(lambda m: REPLY)
    argv = [str(folder), "--root", str(tmp_path)]
    assert main(argv, chat, _contexts) == 1 and not chat.calls
    assert main([*argv, "--allow-corpus-drift"], chat, _contexts) == 0
    summary = json.loads((folder / "judge-summary.json").read_text("utf-8"))
    assert summary["corpus_drift"]


def test_calibration_sheet_then_agreement(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    folder = _run(tmp_path, refuse_e=False)
    sheet, judged = tmp_path / "sheet.md", tmp_path / "judge.jsonl"
    argv = [str(folder), "--root", str(tmp_path), "--calibration", "5",
            "--sheet", str(sheet), "--sheet-judge", str(judged)]  # fmt: skip
    assert main(argv, FakeChat(lambda m: REPLY), _contexts) == 0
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
    printed = capsys.readouterr().out
    assert "5/5 graded; agreement 0.800" in printed
    assert "kappa uninformative" in printed  # the judge said faithful throughout


PAST = {**SAMPLES[0], "question": "Ngày 01/06/2024 vượt đèn đỏ bị phạt bao nhiêu?"}


def test_rebuild_follows_the_run_prompt_version() -> None:
    # answer-v1 never had the applied-date line; the current version does
    s = load_samples_from([PAST])["A1"]
    run = {"config": "E3", "k_context": 5, "current": "2026-12-02"}
    row = {"retrieved": [[PID]]}
    v1 = e_context({**run, "prompt_version": "answer-v1"}, CHUNKS, {}, None)(s, row)
    v2 = e_context({**run, "prompt_version": PROMPT_VERSION}, CHUNKS, {}, None)(s, row)
    assert "Thời điểm áp dụng" not in v1 and "cũ: phạt 1 triệu" in v1
    assert "Thời điểm áp dụng: 01/06/2024" in v2
    with pytest.raises(Unrebuildable):
        e_context({**run, "prompt_version": "answer-v0"}, CHUNKS, {}, None)


def test_judge_errors_and_skips_are_counted_and_rows_kept(tmp_path: Path) -> None:
    folder = _run(tmp_path)
    rows = (folder / "results.jsonl").read_text("utf-8").splitlines()
    first = json.loads(rows[0])
    rows[0] = json.dumps({**first, "retrieved": [["z#D9"]]})  # not rebuildable
    (folder / "results.jsonl").write_text("\n".join(rows) + "\n", "utf-8")
    calls = []

    def reply(m: list[dict[str, str]]) -> str:
        calls.append(m)
        if len(calls) == 1:
            raise RuntimeError("boom")  # B1's judge call fails
        return REPLY

    assert main([str(folder), "--root", str(tmp_path)], FakeChat(reply), _contexts) == 0
    out = [json.loads(x) for x in (folder / "judge.jsonl").read_text("utf-8").splitlines()]  # fmt: skip
    assert "RuntimeError: boom" in out[1]["error"]
    assert [r["faithfulness"] for r in out] == [None, None, 0.5, 0.5, None]
    summary = json.loads((folder / "judge-summary.json").read_text("utf-8"))
    assert summary["prompt_version"] == "answer-v1"
    assert summary["skipped"] == {
        "total": 2,
        "by_group": {"A": 1, "B": 1},
        "by_reason": {"N chunks hold": 1, "judge error": 1},
    }


def test_cap_stops_before_the_first_call(tmp_path: Path) -> None:
    folder = _run(tmp_path)
    chat = FakeChat(lambda m: REPLY)
    argv = [str(folder), "--root", str(tmp_path), "--max-cost", "0"]
    assert main(argv, chat, _contexts) == 1 and not chat.calls


def _vn(*verdicts: str) -> str:
    return json.dumps({"claims": [{"claim": f"c{i}", "verdict": v, "passage": 1} for i, v in enumerate(verdicts)]})  # fmt: skip


def test_vn_parses_and_scores_claims() -> None:
    chat = FakeChat(lambda m: "```json\n" + _vn("supported", "Unsupported ") + "\n```")
    out = vn_faithfulness(Judge(chat), "q", "ctx", "a")
    assert out["faithfulness"] == 0.5 and out["faithful"] is False
    assert [c["verdict"] for c in out["claims"]] == ["supported", "unsupported"]
    assert len(chat.calls) == 1 and "NGỮ CẢNH:\nctx" in chat.calls[0][0]["content"]
    contra = vn_faithfulness(Judge(FakeChat(lambda m: _vn("supported", "contradicted"))), "q", "c", "a")  # fmt: skip
    assert contra["faithful"] is False
    full = vn_faithfulness(Judge(FakeChat(lambda m: _vn("supported"))), "q", "c", "a")
    assert full == {"faithfulness": 1.0, "faithful": True, "claims": [{"claim": "c0", "verdict": "supported", "passage": 1}]}  # fmt: skip
    # "supported" with no passage named counts as unsupported
    nul = '{"claims": [{"verdict": "supported", "passage": null}]}'
    assert (
        vn_faithfulness(Judge(FakeChat(lambda m: nul)), "q", "c", "a")["faithful"]
        is False
    )


def test_vn_zero_claims_is_faithful() -> None:
    out = vn_faithfulness(Judge(FakeChat(lambda m: '{"claims": []}')), "q", "c", "a")
    assert out["faithfulness"] == 1.0 and out["faithful"] is True


def test_vn_bad_json_retries_once_then_errors() -> None:
    replies = iter(["not json", _vn("supported")])
    chat = FakeChat(lambda m: next(replies))
    assert vn_faithfulness(Judge(chat), "q", "c", "a")["faithful"] is True
    assert len(chat.calls) == 2 and chat.calls[1][1]["content"] == "not json"
    for bad in ("not json", '{"claims": [{"verdict": "maybe"}]}', '{"x": 1}'):
        chat = FakeChat(lambda m, bad=bad: bad)
        out = judge_one(Judge(chat), "vn", "q", "c", "a")
        assert "ValueError" in out["error"] and len(chat.calls) == 2
    with pytest.raises(ValueError):
        parse_claims('{"claims": "none"}')


def test_rejudge_vn_then_agreement(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    folder = _run(tmp_path, refuse_e=False)
    sheet, judged, vn = tmp_path / "sheet.md", tmp_path / "judge.jsonl", tmp_path / "vn.jsonl"  # fmt: skip
    argv = [str(folder), "--root", str(tmp_path), "--calibration", "5",
            "--sheet", str(sheet), "--sheet-judge", str(judged)]  # fmt: skip
    assert main(argv, FakeChat(lambda m: REPLY), _contexts) == 0
    text = sheet.read_text("utf-8")
    sheet.write_text(text.replace("faithful yes/no", "faithful yes", 4).replace("faithful yes/no", "faithful no"), "utf-8")  # fmt: skip
    items = read_sheet(sheet)
    assert len(items) == 5 and items[0]["answer"] == "Tính đến 02/12/2026 phạt 4 triệu."
    last = items[-1]["id"]
    chat = FakeChat(lambda m: _vn("unsupported") if f"Câu hỏi {last[0]}?" in m[0]["content"] else _vn("supported"))  # fmt: skip
    rj = ["--rejudge", str(judged), "--metric", "vn", "--sheet", str(sheet), "--sheet-judge", str(vn)]  # fmt: skip
    assert main(rj, chat) == 0 and len(chat.calls) == 5
    rows = [json.loads(x) for x in vn.read_text("utf-8").splitlines()]
    assert [r["faithful"] for r in rows] == [True] * 4 + [False]
    assert rows[0]["metric"] == "vn-claims-v1"
    capsys.readouterr()
    assert main(["--agreement", "--metric", "vn", "--sheet", str(sheet), "--sheet-judge", str(vn)]) == 0  # fmt: skip
    printed = capsys.readouterr().out
    assert "5/5 graded; agreement 1.000, Cohen's kappa 1.000 (metric vn" in printed


def _row(group: str, **kw: object) -> dict:
    return {"run": "r", "id": "x", "group": group, "states_as_of": True, "faithfulness": None, **kw}  # fmt: skip


SUPPORTED = {"verdict": "supported", "passage": 1}
FIXTURE = [
    _row("A", faithfulness=1.0, faithful=True, claims=[SUPPORTED]),
    _row("A", faithfulness=0.5, faithful=False, claims=[SUPPORTED, {"verdict": "unsupported", "passage": None}]),
    _row("A", faithfulness=1.0, faithful=True, claims=[]),  # zero-claim answer
    # stored faithful under the old rule; rescored: null passage fails
    _row("B", faithfulness=1.0, faithful=True, claims=[{"verdict": "supported", "passage": None}]),
    _row("B", states_as_of=None),  # refusal
    _row("B", skipped="context: 0 chunks hold"),
    _row("B", error="ValueError: bad"),
]  # fmt: skip


def test_summary_reports_faithful_rate_and_counts() -> None:
    g = summarize(FIXTURE)
    assert g["A"]["faithful_rate"]["point"] == pytest.approx(2 / 3)
    assert g["A"]["faithfulness"]["point"] == pytest.approx(2.5 / 3)
    assert (
        g["B"]["faithful_rate"]["point"] == 0.0
        and g["B"]["faithfulness"]["point"] == 0.0
    )
    assert g["all"]["faithful_rate"]["n"] == 4
    assert g["A"]["counts"] == {"answers": 3, "judged": 3, "na": 0, "skipped": 0, "errors": 0, "zero_claim": 1}  # fmt: skip
    assert g["B"]["counts"] == {"answers": 4, "judged": 1, "na": 1, "skipped": 1, "errors": 1, "zero_claim": 0}  # fmt: skip
    deepeval = summarize([_row("A", faithfulness=0.4), _row("A", faithfulness=0.5)])
    assert deepeval["A"]["faithful_rate"]["point"] == 0.5


def test_summarize_rebuilds_without_calls(tmp_path: Path) -> None:
    folder = tmp_path / "run"
    folder.mkdir()
    (folder / "run.json").write_text(json.dumps({"run_id": "r", "prompt_version": "answer-v1"}), "utf-8")  # fmt: skip
    (folder / "results.jsonl").write_text("", "utf-8")
    (folder / "judge.jsonl").write_text("".join(json.dumps(r) + "\n" for r in FIXTURE), "utf-8")  # fmt: skip
    old = {"judge_model": "gpt-4.1-mini", "judge_deployment": "draft-mini", "metric": "vn-claims-v1", "groups": {}}  # fmt: skip
    (folder / "judge-summary.json").write_text(json.dumps(old), "utf-8")
    chat = FakeChat(lambda m: pytest.fail("no judge call"))  # type: ignore[arg-type,return-value]
    assert main(["--summarize", str(folder)], chat) == 0
    out = json.loads((folder / "judge-summary.json").read_text("utf-8"))
    assert (
        out["reported"] == "faithful_rate" and out["judge_deployment"] == "draft-mini"
    )
    assert out["calibration"] == "in-sample, 30 items, agreement 0.800, kappa 0.552"
    assert out["prompt_version"] == "answer-v1" and out["skipped"]["total"] == 2
    assert out["groups"]["all"]["counts"]["zero_claim"] == 1
