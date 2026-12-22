"""M9a step 1: group F drafting (contract section 3, eval/draft_multi.py).

Sources: docs/product/evaluation.md section 11.6 (generation, split rule),
docs/product/agent.md section 17.3 (multiple-violation rules), the F contract
section 3. The synthetic world mirrors data/processed/violations.jsonl records.
"""

import json
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pytest

# isort: split
from eval.draft_multi import PROMPT_VERSION, main
from eval.gold_total import compute_total, gold_answer

from eval.schema import Sample, dump_samples, load_samples
from eval.split import clause_key, leaks
from luatgt.llm import FakeChat

ROOT = Path(__file__).resolve().parents[1]
CURRENT = date(2026, 12, 23)
CURRENT_ARGS = ["--current", CURRENT.isoformat()]
D46, D100, D168 = "46/2016/NĐ-CP", "100/2019/NĐ-CP", "168/2024/NĐ-CP"
# (document, valid_from, valid_to) of the five periods of the contract
PERIODS = [
    (D46, date(2016, 8, 1), date(2020, 1, 1)),
    (D100, date(2020, 1, 1), date(2022, 1, 1)),
    (D100, date(2022, 1, 1), date(2025, 1, 1)),
    (D168, date(2025, 1, 1), date(2026, 8, 15)),
    (D168, date(2026, 8, 15), None),
]
MIX_K = {2: 18, 3: 18, 4: 8}
MIX_PERIOD = [3, 5, 8, 12, 16]
DECOYS = {
    "residual": (
        "car",
        "Hành vi chung, trừ các hành vi vi phạm quy định tại điểm a khoản 2;",
        100_000,
        200_000,
    ),
    "warning": ("car", "Hành vi chỉ bị cảnh cáo", None, None),
    "no-vehicle": (None, "Hành vi của cơ sở đào tạo", 100_000, 200_000),
    "truck": ("truck", "Hành vi của xe tải", 100_000, 200_000),
}


def period_of(day: date) -> int:
    for i, (_, start, end) in enumerate(PERIODS):
        if start <= day and (end is None or day < end):
            return i
    raise AssertionError(f"{day} is outside every period")


def _violation(
    pid: str,
    i: int,
    p: int,
    vehicle: str | None,
    text: str,
    lo: int | None,
    hi: int | None,
) -> dict[str, object]:
    doc, start, end = PERIODS[p]
    suspension = (10, 12) if i % 9 == 0 else (None, None)
    points = (2, 4, 6)[i % 3] if p >= 3 and i % 4 == 0 else None
    return {
        "provision_id": pid,
        "document_id": doc,
        "vehicle_type": vehicle,
        "behavior_text": text,
        "fine_min": lo,
        "fine_max": hi,
        "suspension_min_months": suspension[0],
        "suspension_max_months": suspension[1],
        "points_deducted": points,
        "other_penalties": [],
        "source_ids": [pid],
        "valid_from": start.isoformat(),
        "valid_to": end.isoformat() if end else None,
        "org_fine_min": None,
        "org_fine_max": None,
    }


@dataclass(frozen=True)
class World:
    violations: Path
    corpus: Path
    base: Path
    records: list[dict[str, object]]
    base_split: dict[str, str]  # clause key -> split


def make_world(root: Path, n: int) -> World:
    """n clauses per document (one point each) over the five periods, decoys
    that must never be drafted, and a base dataset that pins some clauses."""
    root.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, object]] = []
    provisions: dict[str, list[dict[str, object]]] = {}
    versions: dict[str, list[dict[str, object]]] = {}
    seen_v: set[tuple[str, str]] = set()
    seen_p: set[str] = set()

    def add(
        doc: str,
        p: int,
        pid: str,
        text: str,
        vehicle: str | None,
        lo: int | None,
        hi: int | None,
        i: int,
    ) -> None:
        records.append(_violation(pid, i, p, vehicle, text, lo, hi))
        _, start, end = PERIODS[p]
        for unit, body in _units(pid, text, lo, hi):
            if (unit, start.isoformat()) in seen_v:
                continue
            seen_v.add((unit, start.isoformat()))
            versions.setdefault(doc, []).append(
                {
                    "provision_id": unit,
                    "heading": "",
                    "content": body,
                    "valid_from": start.isoformat(),
                    "valid_to": end.isoformat() if end else None,
                    "amended_by": None,
                }
            )
            if unit not in seen_p:
                seen_p.add(unit)
                provisions.setdefault(doc, [])
                art, cl, pt = _parts(unit)
                provisions[doc].append(
                    {
                        "id": unit,
                        "document_id": doc,
                        "article": art,
                        "clause": cl,
                        "point": pt,
                        "parent_id": _parent(unit),
                        "heading": "",
                        "text": body,
                    }
                )

    for p, (doc, _, _) in enumerate(PERIODS):
        for i in range(n):
            pid = f"{doc}#D{i // 6 + 1}.K{i % 6 + 1}.a"
            lo = 100_000 * (1 + i % 7) * (p + 1)
            hi = lo + 50_000 * (1 + i % 5)
            vehicle = "motorbike" if i % 2 == 0 else "car"
            add(doc, p, pid, f"Hành vi thử nghiệm mã {i:04d}", vehicle, lo, hi, i)
        for j, (vehicle, text, lo, hi) in enumerate(DECOYS.values()):
            add(doc, p, f"{doc}#D90{j + 1}.K1.a", text, vehicle, lo, hi, 1)
    for doc, plist in provisions.items():
        payload = {
            "document_id": doc,
            "provisions": plist,
            "versions": versions[doc],
            "problems": [],
        }
        name = doc.replace("/", "-").replace("Đ", "D") + ".json"
        (root / "consolidated").mkdir(exist_ok=True)
        (root / "consolidated" / name).write_text(
            json.dumps(payload, ensure_ascii=False), encoding="utf-8"
        )
    vio = root / "violations.jsonl"
    vio.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records),
        encoding="utf-8",
    )
    base_split: dict[str, str] = {}
    base: list[Sample] = []
    for doc in (D46, D100, D168):
        for i in range(min(20, n)):
            split = "dev" if (i // 2) % 2 == 0 else "test"
            pid = f"{doc}#D{i // 6 + 1}.K{i % 6 + 1}.a"
            base_split[clause_key(pid)] = split
            base.append(
                Sample(
                    f"A{len(base) + 1:03d}",
                    "Phạt bao nhiêu?",
                    date(2026, 12, 2),
                    (pid,),
                    "Phạt tiền từ 1 đồng.",
                    "A",
                    "car",
                    split,
                    "legal",
                )
            )
    base_path = root / "base.jsonl"
    dump_samples(base, base_path)
    return World(vio, root / "consolidated", base_path, records, base_split)


def _parts(unit: str) -> tuple[str, str | None, str | None]:
    path = unit.partition("#")[2].split(".")
    art = path[0][1:]
    return (
        art,
        path[1][1:] if len(path) > 1 else None,
        path[2] if len(path) > 2 else None,
    )


def _parent(unit: str) -> str | None:
    head, _, _ = unit.rpartition(".")
    return head if "." in unit.partition("#")[2] else None


def _units(
    pid: str, text: str, lo: int | None, hi: int | None
) -> list[tuple[str, str]]:
    clause = clause_key(pid)
    article = clause.rpartition(".")[0]
    fine = (
        f"Phạt tiền từ {lo:,} đồng đến {hi:,} đồng".replace(",", ".")
        if lo
        else "Cảnh cáo"
    )
    return [
        (article, ""),
        (clause, f"{fine} đối với người điều khiển xe:"),
        (pid, text + ";"),
    ]


def prompt_of(messages: list[dict[str, str]]) -> str:
    return "\n".join(m["content"] for m in messages)


def run(
    world: World,
    out: Path,
    per_split: int,
    seed: int = 0,
    *extra: str,
    chat: FakeChat | None = None,
) -> tuple[int, FakeChat]:
    chat = chat or FakeChat(lambda m: "  Câu hỏi thử nghiệm?\n ")
    argv = [
        *CURRENT_ARGS,
        "--seed",
        str(seed),
        "--out",
        str(out),
        "--violations",
        str(world.violations),
        "--corpus",
        str(world.corpus),
        "--base",
        str(world.base),
        "--per-split",
        str(per_split),
        *extra,
    ]
    return main(argv, chat), chat


@pytest.fixture(scope="module")
def world(tmp_path_factory: pytest.TempPathFactory) -> World:
    return make_world(tmp_path_factory.mktemp("world"), 400)


@dataclass(frozen=True)
class Run:
    code: int
    out: Path
    chat: FakeChat
    drafts: list[Sample]


@pytest.fixture(scope="module")
def full(world: World, tmp_path_factory: pytest.TempPathFactory) -> Run:
    out = tmp_path_factory.mktemp("out44")
    code, chat = run(world, out, 44)
    return Run(code, out, chat, load_samples(out / "drafts.jsonl"))


def _by_split(drafts: list[Sample], split: str) -> list[Sample]:
    return [d for d in drafts if d.split == split]


def test_prompt_version_is_draft_f_v1() -> None:
    assert PROMPT_VERSION == "draft-f-v1"


def test_writes_88_drafts_and_review_sheet(full: Run) -> None:
    assert full.code == 0
    assert (full.out / "review.md").is_file()
    assert len(full.drafts) == 88
    assert len(full.chat.calls) == 88  # one chat call per draft


def test_ids_category_and_split_order(full: Run) -> None:
    assert [d.id for d in full.drafts] == [f"F{i:03d}" for i in range(1, 89)]
    assert {d.category for d in full.drafts} == {"F"}
    assert [d.split for d in full.drafts] == ["dev"] * 44 + ["test"] * 44


def test_question_is_the_stripped_chat_reply(full: Run) -> None:
    assert {d.question for d in full.drafts} == {"Câu hỏi thử nghiệm?"}


@pytest.mark.parametrize("split", ["dev", "test"])
def test_rows_per_draft_mix_is_18_18_8(full: Run, split: str) -> None:
    k = Counter(len(d.gold_rows or ()) for d in _by_split(full.drafts, split))
    assert dict(k) == MIX_K


@pytest.mark.parametrize("split", ["dev", "test"])
def test_period_mix_is_3_5_8_12_16(full: Run, split: str) -> None:
    c = Counter(period_of(d.as_of) for d in _by_split(full.drafts, split))
    assert [c[i] for i in range(5)] == MIX_PERIOD


@pytest.mark.parametrize("split", ["dev", "test"])
def test_style_is_half_legal_half_colloquial(full: Run, split: str) -> None:
    n = sum(d.style == "colloquial" for d in _by_split(full.drafts, split))
    assert abs(n - 22) <= 1
    assert {d.style for d in full.drafts} == {"legal", "colloquial"}


def test_every_row_is_a_violation_record_valid_at_as_of(
    full: Run, world: World
) -> None:
    for d in full.drafts:
        assert d.as_of <= CURRENT
        assert d.vehicle_type in ("motorbike", "car")
        keys = [clause_key(r.provision_id) for r in d.gold_rows or ()]
        assert len(set(keys)) == len(keys), f"{d.id}: two rows share a clause"
        assert 2 <= len(keys) <= 4
        for row in d.gold_rows or ():
            hits = [
                r
                for r in world.records
                if r["provision_id"] == row.provision_id
                and date.fromisoformat(str(r["valid_from"])) <= d.as_of
                and (
                    r["valid_to"] is None
                    or d.as_of < date.fromisoformat(str(r["valid_to"]))
                )
            ]
            assert len(hits) == 1, f"{d.id}: {row.provision_id} not valid at {d.as_of}"
            (rec,) = hits
            assert rec["vehicle_type"] == d.vehicle_type
            assert (row.fine_min, row.fine_max) == (rec["fine_min"], rec["fine_max"])
            assert row.points == rec["points_deducted"]
            assert row.suspension_min_months == rec["suspension_min_months"]
            assert row.suspension_max_months == rec["suspension_max_months"]


def test_excluded_records_are_never_drafted(full: Run) -> None:
    # residual "trừ các hành vi", fine None, vehicle None and other vehicles
    for d in full.drafts:
        assert not any("#D90" in p for p in d.gold_provision_ids), d.id


def test_gold_fields_follow_rows(full: Run) -> None:
    for d in full.drafts:
        rows = d.gold_rows or ()
        total = compute_total(rows, d.as_of)
        assert d.gold_total == total
        assert d.gold_answer == gold_answer(rows, total)
        assert d.gold_provision_ids == tuple(r.provision_id for r in rows)
        assert (d.gold_total.points is None) == (d.as_of < date(2025, 1, 1))  # type: ignore[union-attr]


def test_clause_pools_are_disjoint_and_keep_the_base_split(
    full: Run, world: World
) -> None:
    base = load_samples(world.base)
    assert leaks([*base, *full.drafts]) == []
    for d in full.drafts:
        for r in d.gold_rows or ():
            pinned = world.base_split.get(clause_key(r.provision_id))
            if pinned:
                assert pinned == d.split, (
                    f"{d.id}: {r.provision_id} moves a base clause"
                )


def test_prompt_states_behaviors_vehicle_and_date_but_no_amounts(full: Run) -> None:
    prompts = [prompt_of(m) for m in full.chat.calls]
    for d in full.drafts:
        rows = d.gold_rows or ()
        behaviors = [
            f"Hành vi thử nghiệm mã {_index(r.provision_id):04d}" for r in rows
        ]
        named = [p for p in prompts if all(b in p for b in behaviors)]
        assert len(named) == 1, f"{d.id}: {len(named)} prompts name every behavior"
        text = named[0]
        terms = (
            ("xe máy", "mô tô") if d.vehicle_type == "motorbike" else ("ô tô", "xe hơi")
        )
        assert any(t in text for t in terms), f"{d.id}: vehicle missing"
        d_ = d.as_of
        shown = [
            d_.isoformat(),
            d_.strftime("%d/%m/%Y"),
            f"ngày {d_.day} tháng {d_.month} năm {d_.year}",
        ]
        if period_of(d.as_of) == 4:
            assert not any(s in text for s in shown), (
                f"{d.id}: current period shows a date"
            )
        else:
            assert any(s in text for s in shown), f"{d.id}: date missing"
        for r in rows:
            for amount in (r.fine_min, r.fine_max):
                assert f"{amount:,}".replace(",", ".") not in text
                assert str(amount) not in text
            if r.points:
                assert not re.search(rf"\b{r.points}\s*điểm", text)


def _index(pid: str) -> int:
    art, cl, _ = _parts(pid)
    return (int(art) - 1) * 6 + int(cl or 1) - 1


def test_review_sheet_blocks(full: Run) -> None:
    sheet = (full.out / "review.md").read_text(encoding="utf-8")
    assert sheet.count("- [ ] giữ  [ ] sửa  [ ] bỏ") == 88
    assert all(f"## F{i:03d}\n" in sheet for i in (1, 44, 45, 88))
    first = full.drafts[0]
    block = sheet.split("## F001\n")[1].split("\n## ")[0]
    assert "- Câu hỏi: Câu hỏi thử nghiệm?" in block
    assert f"- as_of: {first.as_of} · split: dev · xe: {first.vehicle_type}" in block
    rows = first.gold_rows or ()
    for n, r in enumerate(rows, 1):
        lo, hi = (f"{x:,}".replace(",", ".") for x in (r.fine_min, r.fine_max))
        points = "—" if r.points is None else str(r.points)
        susp = (
            "—"
            if r.suspension_max_months is None
            else f"{r.suspension_min_months}–{r.suspension_max_months} tháng"
        )
        assert (
            f"- Dòng {n}: {r.provision_id} · phạt {lo}–{hi} đồng · điểm {points} · tước {susp}"
            in block
        )
    assert block.count("  > ") >= len(rows)
    total = first.gold_total
    assert total is not None
    lo, hi = (f"{x:,}".replace(",", ".") for x in (total.fine_min, total.fine_max))
    pts = "—" if total.points is None else str(total.points)
    assert f"- Tổng: {lo}–{hi} đồng · điểm {pts}" in block


def test_review_sheet_shows_the_version_text_valid_at_as_of(full: Run) -> None:
    sheet = (full.out / "review.md").read_text(encoding="utf-8")
    for d in full.drafts[:10]:
        block = sheet.split(f"## {d.id}\n")[1].split("\n## ")[0]
        for r in d.gold_rows or ():
            lo = f"{r.fine_min:,}".replace(",", ".")
            assert f"Phạt tiền từ {lo} đồng" in block  # parent clause text first
            assert f"Hành vi thử nghiệm mã {_index(r.provision_id):04d}" in block


def test_same_inputs_same_bytes_and_refusal_without_force(
    world: World, tmp_path: Path
) -> None:
    out = tmp_path / "d"
    assert run(world, out, 6)[0] == 0
    first = {n: (out / n).read_bytes() for n in ("drafts.jsonl", "review.md")}
    # refuses to overwrite a review sheet; nothing changes
    code, chat = run(world, out, 6, 1)
    assert code != 0 and chat.calls == []
    assert {n: (out / n).read_bytes() for n in first} == first
    # --force regenerates the same bytes from the same inputs
    assert run(world, out, 6, 0, "--force")[0] == 0
    assert {n: (out / n).read_bytes() for n in first} == first


def test_other_seed_draws_other_drafts(world: World, tmp_path: Path) -> None:
    assert run(world, tmp_path / "a", 6, 0)[0] == 0
    assert run(world, tmp_path / "b", 6, 1)[0] == 0
    assert (tmp_path / "a" / "drafts.jsonl").read_bytes() != (
        tmp_path / "b" / "drafts.jsonl"
    ).read_bytes()


def test_refusal_writes_nothing_even_in_a_fresh_folder_with_only_review(
    world: World, tmp_path: Path
) -> None:
    out = tmp_path / "d"
    out.mkdir()
    (out / "review.md").write_text("human work\n", encoding="utf-8")
    code, _ = run(world, out, 6)
    assert code != 0
    assert (out / "review.md").read_text(encoding="utf-8") == "human work\n"
    assert not (out / "drafts.jsonl").exists()


@pytest.mark.parametrize("per_split", [4, 10])
def test_other_sizes_give_per_split_drafts_each(
    world: World, tmp_path: Path, per_split: int
) -> None:
    out = tmp_path / "d"
    assert run(world, out, per_split)[0] == 0
    drafts = load_samples(out / "drafts.jsonl")
    assert Counter(d.split for d in drafts) == {"dev": per_split, "test": per_split}
    assert [d.split for d in drafts] == ["dev"] * per_split + ["test"] * per_split


def test_small_pool_exits_nonzero_naming_the_split_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tiny = make_world(tmp_path / "tiny", 8)
    out = tmp_path / "d"
    code, _ = run(tiny, out, 44)
    err = capsys.readouterr().err
    assert code != 0
    assert "dev" in err or "test" in err
    assert not (out / "drafts.jsonl").exists() and not (out / "review.md").exists()


def test_without_chat_and_deployment_fails_before_drafting(
    world: World,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.delenv("AZURE_OPENAI_DRAFT_DEPLOYMENT", raising=False)
    out = tmp_path / "d"
    argv = [
        *CURRENT_ARGS,
        "--out",
        str(out),
        "--violations",
        str(world.violations),
        "--corpus",
        str(world.corpus),
        "--base",
        str(world.base),
    ]
    assert main(argv) != 0
    assert "AZURE_OPENAI_DRAFT_DEPLOYMENT" in capsys.readouterr().err
    assert not out.exists()


REAL = ROOT / "data" / "processed"
V2 = ROOT / "eval" / "data" / "luatgt-temporalqa-v2.jsonl"


@pytest.mark.skipif(
    not (REAL / "violations.jsonl").exists() or not (REAL / "consolidated").is_dir(),
    reason="data/processed is gitignored; needs the ingested corpus",
)
def test_real_data_gives_the_contract_mix(tmp_path: Path) -> None:
    out = tmp_path / "d"
    chat = FakeChat(lambda m: "Câu hỏi thử?")
    argv = [
        *CURRENT_ARGS,
        "--out",
        str(out),
        "--violations",
        str(REAL / "violations.jsonl"),
        "--corpus",
        str(REAL / "consolidated"),
        "--base",
        str(V2),
    ]
    assert main(argv, chat) == 0
    drafts = load_samples(out / "drafts.jsonl")
    base = load_samples(V2)
    assert len(drafts) == 88
    assert leaks([*base, *drafts]) == []
    for split in ("dev", "test"):
        mine = _by_split(drafts, split)
        assert len(mine) == 44
        k = Counter(len(d.gold_rows or ()) for d in mine)
        assert dict(k) == MIX_K
        c = Counter(period_of(d.as_of) for d in mine)
        assert [c[i] for i in range(5)] == MIX_PERIOD
        assert abs(sum(d.style == "colloquial" for d in mine) - 22) <= 1
    assert max(d.as_of for d in drafts) <= CURRENT
    assert min(d.as_of for d in drafts) >= date(2016, 8, 1)
