"""Group F extra drafts for one split (plan M9a step 1e): `--extra N
--extra-split S` appends drafts after a reviewed run without touching it."""

import shutil
from collections import Counter
from pathlib import Path

import pytest

from eval.draft_multi import MAX_REUSE
from eval.schema import load_samples
from eval.split import clause_key
from tests.test_m9a_draft_multi import World, make_world, run


@pytest.fixture(scope="module")
def world(tmp_path_factory: pytest.TempPathFactory) -> World:
    return make_world(tmp_path_factory.mktemp("world"), 400)


@pytest.fixture(scope="module")
def reviewed(world: World, tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("first")
    code, _ = run(world, out, 44)
    assert code == 0
    return out


def _copy(src: Path, tmp_path: Path) -> Path:
    out = tmp_path / "drafts"
    shutil.copytree(src, out)
    return out


def test_extra_appends_drafts_of_one_split(
    world: World, reviewed: Path, tmp_path: Path
) -> None:
    out = _copy(reviewed, tmp_path)
    old_drafts = (out / "drafts.jsonl").read_bytes()
    old_review = (out / "review.md").read_bytes()
    code, chat = run(world, out, 44, 0, "--extra", "3", "--extra-split", "test")
    assert code == 0
    assert len(chat.calls) == 3
    assert (out / "drafts.jsonl").read_bytes().startswith(old_drafts)
    assert (out / "review.md").read_bytes().startswith(old_review)
    drafts = load_samples(out / "drafts.jsonl")
    new = drafts[88:]
    assert [d.id for d in new] == ["F089", "F090", "F091"]
    assert {d.split for d in new} == {"test"}
    assert all(len(d.gold_rows or ()) in (3, 4) for d in new)
    review = (out / "review.md").read_text(encoding="utf-8")
    assert all(f"## {d.id}\n" in review for d in new)


def test_extra_keeps_clause_pools_and_reuse_cap(
    world: World, reviewed: Path, tmp_path: Path
) -> None:
    out = _copy(reviewed, tmp_path)
    assert run(world, out, 44, 0, "--extra", "3", "--extra-split", "test")[0] == 0
    drafts = load_samples(out / "drafts.jsonl")
    dev = {
        clause_key(r.provision_id)
        for d in drafts
        if d.split == "dev"
        for r in d.gold_rows or ()
    }
    test_rows = [
        clause_key(r.provision_id)
        for d in drafts
        if d.split == "test"
        for r in d.gold_rows or ()
    ]
    assert not dev & set(test_rows)
    assert max(Counter(test_rows).values()) <= MAX_REUSE
    sets = [frozenset(r.provision_id for r in d.gold_rows or ()) for d in drafts]
    assert len(sets) == len(set(sets))


def test_extra_needs_an_existing_run_and_a_known_split(
    world: World, reviewed: Path, tmp_path: Path
) -> None:
    empty = tmp_path / "empty"
    assert run(world, empty, 44, 0, "--extra", "2", "--extra-split", "test")[0] == 1
    out = _copy(reviewed, tmp_path)
    assert run(world, out, 44, 0, "--extra", "2", "--extra-split", "nope")[0] == 1
    assert run(world, out, 44, 0, "--extra", "0", "--extra-split", "test")[0] == 1
