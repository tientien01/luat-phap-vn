# Execution Plan: M1 Corpus Manifest and Article/Clause/Point Parser

Date: 2026-11-30

## Status

Active (branch `feat/m1-parser`)

## Outcome

- `data/sources.yaml` lists every v1 corpus document, with its official
  source URL, local file, sha256, download date and the source used to
  verify its effective dates.
- `luatgt.ingest.fetch` checks that every manifest file exists and matches
  its hash.
- `luatgt.ingest.parse` turns a decree or law into an
  Article → Clause → Point tree.
- Done when (SPEC §13): all Articles of Decree 168/2024/NĐ-CP parse
  correctly, proven by fixture tests.

## Context

- Milestone: [roadmap §13](../../roadmap.md) M1.
- Corpus and manifest format: [corpus §3](../../product/corpus.md).
- Structure, chunking and validation: [chunking §5](../../product/chunking.md),
  §5.1 and §5.4.
- Target layout: [repo layout §12](../../architecture/repo-layout.md)
  (`src/luatgt/ingest/fetch.py`, `parse.py`; `tests/fixtures/`).
- Git: [ADR 0001](../../decisions/0001-git-workflow.md), one PR when M1 is done.

## Scope

In scope:

- Download the corpus by hand (user) and register it in `data/sources.yaml`.
- Update the corpus §3.1 table with documents issued after the SPEC was
  written (see Open Questions).
- `fetch.py`: read the manifest and verify the hashes. Re-downloading is
  optional and deferred.
- `parse.py`: normalize the text (Unicode NFC, re-join lines), then build the
  Article/Clause/Point tree, including Chapter/Section headings for context.
- Fixture tests built from real Decree 168/2024 excerpts.
- Structural invariant checks from §5.4: contiguous Article/Clause
  numbering, Vietnamese Point order.

Out of scope (M2+):

- Applying amendments and building provision versions (`consolidate.py`).
- Resolving references (`references.py`).
- Structured extraction, coverage report and DB load.
- Parsing amending decrees into amendment commands. M1 only needs their
  Article tree.

## Approach

1. Manifest: the user downloads the files into `data/raw/`. Write
   `data/sources.yaml`, compute the sha256 hashes, record the vbpl.vn
   verification.
2. `fetch.py` + tests: a missing file or a hash mismatch must fail with a
   message that names the document.
3. Text extraction: `.docx`/`.doc`/`.pdf` → plain text. Pick the library
   once the real file formats are known (see Open Questions).
4. `parse.py`: a line-oriented state machine. Recognize `Chương`, `Mục`,
   `Điều N.`, `N.` (clause), `a)` (point, Vietnamese alphabet including `đ`).
5. Fixtures: commit excerpts of Decree 168 as text into `tests/fixtures/`
   (legal normative documents are not copyrighted, see §3.2). Write the
   expected trees for representative Articles, plus a whole-document test:
   Article count matches the table of contents and every invariant passes.
6. Run the parser on the other decrees and laws. Record failures; fix them
   only if they are cheap.

## Risks And Recovery

- Text extraction loses structure (PDF line breaks, tables). Prefer `.docx`
  from Công báo; fall back to PDF only per document.
- Wrong document numbers or effective dates. Cross-check on vbpl.vn and
  record the source in `verified_validity_from`.
- `data/raw/` is gitignored, so CI cannot see the full documents.
  Whole-document tests skip when the file is absent; fixture excerpts always
  run.
- Recovery: work stays on `feat/m1-parser`; `main` is untouched until the
  M1 PR.

## Progress

- [x] Create branch `feat/m1-parser` from `main`.
- [x] Draft this plan.
- [x] Resolve Open Questions 1 and 3.
- [x] Update corpus §3 (table, manifest format); fix the roadmap's manifest path.
- [x] User: download the corpus into `data/raw/` (2026-11-30: all 10
      required documents present; Article headings contiguous in 46/2016,
      100/2019, 168/2024, 23/2008, 36/2024, 35/2024, 15/2012).
- [x] Write `data/sources.yaml` with hashes (2026-11-30: 10 documents,
      15 files, `python -m luatgt.ingest.fetch` reports 0 problems).
- [ ] User: verify effective dates on vbpl.vn; fill `verified_validity_from`;
      confirm each `source_url` is the page actually downloaded from.
- [x] `fetch.py` + tests (`pyyaml` in group `ingest`; CI syncs that group).
- [ ] Text extraction for the chosen formats.
- [ ] `parse.py` + structural invariant checks.
- [ ] Decree 168 fixture tests: all Articles pass.
- [ ] Smoke-run the parser on the remaining documents; log the results here.
- [ ] Tag `m1` after the PR is merged (ADR 0001 rule 5).

## Decisions

- 2026-11-30: Manifest path is `data/sources.yaml` (corpus §3.2 and repo
  layout §12). The roadmap's `sources.yaml` is a typo; fix it in this branch.
- 2026-11-30: Add Decree 238/2026 to the corpus; record Decrees 336/2025 and
  81/2026 only as end-of-validity events for Decree 100/2019 (user OK).
- 2026-11-30: VBHN consolidated texts are a cross-check only, not corpus
  input (user OK).
- 2026-11-30: A document published in several parts gets one manifest file
  entry per part (`files:` list, reading order), named `<id>_part<N>`.
- 2026-11-30: Text extraction (user chose option a). Convert legacy `.doc`
  to `.docx` with headless LibreOffice into `data/processed/`, then read it
  with `python-docx`. Read PDFs with `pypdf`. Originals in `data/raw/` stay
  untouched so their manifest hashes remain valid.

## Open Questions

1. **LibreOffice is not installed.** Install it locally (winget) or run the
   conversion in a Docker container. CI never converts; it uses committed
   fixture excerpts only.

## Validation

- Focused proof: `uv run pytest tests/` with the Decree 168 fixtures (tree
  shape for representative Articles; invariant checks pass) and fetch tests
  (missing file, bad hash).
- Integration proof: the parser runs over every file in `data/sources.yaml`;
  the Article count of Decree 168 matches its table of contents.
- Repository-required checks: `uv run pytest`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy src`.

## Result

Complete after implementation.
