import hashlib
from pathlib import Path

import pytest

from luatgt.ingest.fetch import MANIFEST, load_manifest, verify

REPO = Path(__file__).resolve().parents[1]


def _manifest(tmp_path: Path, sha: str) -> Path:
    m = tmp_path / "sources.yaml"
    m.write_text(
        f"""
- id: "1/2024/NĐ-CP"
  source_url: "https://example.invalid/doc"
  files:
    - path: "raw/doc.docx"
      sha256: "{sha}"
  downloaded_at: 2026-11-30
  verified_validity_from: null
""",
        encoding="utf-8",
    )
    return m


def test_intact_file_passes(tmp_path: Path) -> None:
    (tmp_path / "raw").mkdir()
    (tmp_path / "raw/doc.docx").write_bytes(b"law")
    docs = load_manifest(_manifest(tmp_path, hashlib.sha256(b"law").hexdigest()))
    assert verify(docs, tmp_path) == []


def test_missing_file_is_reported(tmp_path: Path) -> None:
    docs = load_manifest(_manifest(tmp_path, "0" * 64))
    [problem] = verify(docs, tmp_path)
    assert problem.startswith("1/2024/NĐ-CP: missing")


def test_hash_mismatch_is_reported(tmp_path: Path) -> None:
    (tmp_path / "raw").mkdir()
    (tmp_path / "raw/doc.docx").write_bytes(b"tampered")
    docs = load_manifest(_manifest(tmp_path, hashlib.sha256(b"law").hexdigest()))
    [problem] = verify(docs, tmp_path)
    assert "sha256" in problem and "1/2024/NĐ-CP" in problem


def test_malformed_hash_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="1/2024/NĐ-CP"):
        load_manifest(_manifest(tmp_path, "not-a-hash"))


def test_repo_manifest_is_well_formed() -> None:
    docs = load_manifest(REPO / MANIFEST)
    assert "168/2024/NĐ-CP" in {d.id for d in docs}
    for d in docs:
        for f in d.files:
            assert f.path.parts[:2] == ("data", "raw"), f.path


def test_article_count_must_be_positive(tmp_path: Path) -> None:
    m = _manifest(tmp_path, "0" * 64)
    m.write_text(m.read_text(encoding="utf-8") + "  articles: 0\n", encoding="utf-8")
    with pytest.raises(ValueError, match="articles must be a positive integer"):
        load_manifest(m)


def test_effective_to_must_be_a_date(tmp_path: Path) -> None:
    m = _manifest(tmp_path, "0" * 64)
    m.write_text(
        m.read_text(encoding="utf-8") + "  effective_to: 2026-05-15\n", encoding="utf-8"
    )
    [doc] = load_manifest(m)
    assert str(doc.effective_to) == "2026-05-15"
    m.write_text(
        m.read_text(encoding="utf-8").replace("2026-05-15", "soon"), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="effective_to"):
        load_manifest(m)
