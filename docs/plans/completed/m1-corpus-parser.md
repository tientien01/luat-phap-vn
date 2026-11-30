# Execution Plan: M1 Corpus Manifest and Article/Clause/Point Parser

Date: 2026-11-30

## Status

Completed 2026-12-01 (PR #7, squash commit `bcb40b0`, tag `m1`)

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
- [x] User: verify effective dates (2026-12-01; external review checked
      against the raw files: Decree 336/2025 does not amend 168/2024; Law
      118/2025, not 112/2025, amends 35/2024 and 36/2024). Corpus §3.1,
      `verified_validity_from` and Law 118/2025 added.
- [x] User: confirm each `source_url` is the page actually downloaded from (2026-12-01).
- [x] `fetch.py` + tests (`pyyaml` in group `ingest`; CI syncs that group).
- [x] Text extraction for the chosen formats (`ingest/text.py`).
- [x] `parse.py` + structural invariant checks.
- [x] Decree 168 fixture tests: all Articles pass. Whole-document test:
      Articles 1–55, 332 clauses, 909 points, 0 structural problems.
- [x] Smoke-run the parser on the remaining documents
      (`uv run python -m luatgt.ingest.parse`, 2026-11-30):

      | Document | Articles | Clauses | Points | Problems |
      |---|---|---|---|---|
      | 46/2016/NĐ-CP | 82 | 400 | 1010 | 0 |
      | 100/2019/NĐ-CP | 86 | 442 | 1354 | 0 |
      | 123/2021/NĐ-CP | 6 | 107 | 177 | 0 |
      | 168/2024/NĐ-CP | 55 | 332 | 909 | 0 |
      | 238/2026/NĐ-CP | 21 | 47 | 9 | 1 (source) |
      | 23/2008/QH12 | 89 | 363 | 253 | 1 (source) |
      | 36/2024/QH15 | 89 | 440 | 443 | 0 |
      | 35/2024/QH15 | 86 | 388 | 383 | 0 |
      | 15/2012/QH13 | 142 | 432 | 418 | 0 |
      | 67/2020/QH14 | 3 | 75 | 62 | 0 |
      | 118/2025/QH15 | 11 | 123 | 80 | 0 |

      Both problems are defects in the official text, confirmed in the raw
      files: 238/2026 Art. 8 cl. 3 quotes point `c)` without an opening
      quote; 23/2008 Art. 68 cl. 1 jumps from `d)` to `e)` (no `đ)`).
      Route both to `data/manual_review/` in M2. Amending decrees (123/2021,
      238/2026) parse only their own Articles; the quoted amendment
      commands are M2 work.
- [x] Tag `m1` after the PR is merged (ADR 0001 rule 5).

## Decisions

- 2026-11-30: Manifest path is `data/sources.yaml` (corpus §3.2 and repo
  layout §12). The roadmap's `sources.yaml` is a typo; fix it in this branch.
- 2026-11-30: Add Decree 238/2026 to the corpus; record Decrees 336/2025 and
  81/2026 only as end-of-validity events for Decree 100/2019 (user OK).
- 2026-11-30: VBHN consolidated texts are a cross-check only, not corpus
  input (user OK).
- 2026-11-30: A document published in several parts gets one manifest file
  entry per part (`files:` list, reading order), named `<id>_part<N>`.
- 2026-11-30: Text extraction (user chose option a, LibreOffice). Evidence
  changed the detail: `.docx` text drops Word auto-numbering (Decree 168
  Art. 46 lost its "1."), so legacy `.doc` is exported to UTF-8 text with
  `soffice --convert-to txt` into `data/processed/txt/`, which renders the
  numbers. LibreOffice cannot load `238-2026-ND-CP.docx`, so native `.docx`
  is read with `python-docx` and fails loudly on any auto-numbered
  paragraph. PDFs use `pypdf`. Originals in `data/raw/` stay untouched.
- 2026-11-30: Quoted amendment text is tracked per line. Curly quotes nest;
  a straight quote opens at line start or after a space and closes
  elsewhere, so a stray closing quote in the source cannot flip the state.
- 2026-12-01: Add Law 118/2025/QH15 to the corpus; keep Decree 336/2025
  out (it only repeals parts of 100/2019) (user OK).
- 2026-12-01: Law 23/2008 has no downloadable original on vanban, congbao
  or vbpl; keep the file from moit.gov.vn (official ministry portal, page now
  unreachable) and allow ministry portals as a declared fallback (user OK).
- 2026-12-01: Codex branch review (8 findings, all verified, all fixed):
  parser test deps also in `dev` so plain `uv sync` + `uv run pytest` works
  (CI back to plain `uv sync --frozen`); manifest `articles:` holds the
  independently verified Article count (raw-file heading scan) and the
  parser flags an empty or short parse; later parts drop only the Công báo
  header up to "(Tiếp theo …)" (missing marker fails loudly) so leading
  prose continues the open unit; `.doc` text cache is keyed by source hash;
  DOCX numbering inherited from styles fails loudly; a lowercase line right
  after "Điều N." extends the title (128 titles, mostly PDF wraps; longest
  checked by hand); Codex-branch merges need the user's OK.
- 2026-12-01: For M2 — effective dates vary below document level (168/2024
  Art. 53, 238/2026 Art. 18, 35/2024 Art. 85, 118/2025 Art. 11). The
  consolidation step must derive provision-level `valid_from` from each
  document's effective-date article; a per-document date gives wrong
  answers (corpus §3.1 staged-dates table).
- 2026-11-30: Text helpers live in `src/luatgt/ingest/text.py`, a module
  not listed in SPEC §12; parsing stays in `parse.py` as listed.

## Open Questions

None. (LibreOffice installed by the user 2026-11-30; CI never converts and
uses committed fixture excerpts only.)

## Validation

- Focused proof: `uv run pytest tests/` with the Decree 168 fixtures (tree
  shape for representative Articles; invariant checks pass) and fetch tests
  (missing file, bad hash).
- Integration proof: the parser runs over every file in `data/sources.yaml`;
  the Article count of Decree 168 matches its table of contents.
- Repository-required checks: `uv run pytest`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy src`.

## Result

Verified outcome (2026-12-01, CI green on PR #7):

- Decree 168/2024 parses to Articles 1–55, 332 clauses, 909 points, 0
  structural problems (whole-document test, local only: needs `data/raw/`).
- 11 documents, 16 files in `data/sources.yaml`; `fetch` reports 0 hash
  problems; 9/11 documents parse with 0 structural problems; the other two
  are defects in the official texts (238/2026 Art. 8, 23/2008 Art. 68).
- `uv run pytest`: 21 passed; ruff, ruff format, mypy clean.

Limitations:

- Clause/point text content is checked by eye on fixtures only; PDF sources
  (46/2016, 35/2024, 15/2012) are checked by count and order, not text.
- Article counts for 123/2021 and 67/2020 rest on the last Article being the
  implementation Article, not on an independent heading scan.
- Law 23/2008 comes from a ministry fallback page that is now unreachable.
- Harness changes from this milestone are `pending fresh rerun`.

Follow-up for M2: consolidation must derive provision-level effective dates
(corpus §3.1 staged-dates table); route the two source defects to
`data/manual_review/`; stale caches in `data/processed/` (old `docx/`,
unhashed `.txt`) await the user's OK to delete.
