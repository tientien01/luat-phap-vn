# Execution Plan: M2 consolidation, versions, references, validation

Date: 2026-12-01

## Status

Active (awaiting plan approval, Gate 1: touches SPEC §4 temporal behavior)

## Outcome

Roadmap §13 M2 "done when":

1. The consolidated text of one Decree 100/2019 Article amended by Decree
   123/2021 is retrievable at 3 dates: before 2022-01-01 (original text),
   after 2022-01-01 (amended text), and after 2026-05-15 (no valid version,
   because 100/2019 is fully repealed).
2. `data/reports/ingest_<date>.json` is generated with the §5.4 coverage
   fields that exist by M2.
3. A spot-check precision figure is recorded in that report.

## Context

- Temporal model and consolidation: [SPEC §4](../../product/temporal-model.md).
- Corpus, staged dates, relations: [SPEC §3.1](../../product/corpus.md).
- References §5.2 item 3, validation and coverage §5.4:
  [chunking.md](../../product/chunking.md).
- Schema (`provisions`, `provision_versions`, `references_`):
  [SPEC §6](../../architecture/data-model.md).
- Module names: [SPEC §12](../../architecture/repo-layout.md)
  (`consolidate.py`, `references.py`, `validate.py`, `data/manual_review/`,
  `data/reports/`).
- M1 output and M2 follow-ups:
  [m1-corpus-parser.md](../completed/m1-corpus-parser.md) (Result section).
- Git: [ADR 0001](../../decisions/0001-git-workflow.md). Branch
  `feat/m2-consolidation`, one PR when M2 is done.

## Scope

In scope:

- Provision ids per §6 (`<doc>#D<art>.K<clause>.<point>`) built from the
  parser tree.
- Amendment command parser for 123/2021 → 100/2019: amend (`sửa đổi`),
  insert (`bổ sung ... vào sau`), repeal (`bãi bỏ`), multi-target commands
  ("các điểm a, b và c khoản 2").
- Version builder: `valid_from`/`valid_to` per §4.2/§4.3, document end
  dates from §3.1, staged provision dates from the §3.1 table.
- `as_of(provision_id, date)` lookup returning the one valid version or none.
- Internal reference parser (§5.2 item 3) for "điểm b khoản 1 Điều này",
  "khoản 2 Điều 5 Nghị định này"; cross-document references go to manual
  review in v1.
- `validate.py`: Structure, Temporal, Consolidation and References checks
  from §5.4; failures written to `data/manual_review/*.yaml`, including the
  two M1 source defects (238/2026 Art. 8, 23/2008 Art. 68).
- Coverage report with: provisions parsed / structural checks passed (%),
  references resolved (%), amendments applied (%), spot-check precision.

Out of scope:

- Postgres, embeddings, `index.py` (M4; M2 writes JSON files).
- Numeric and Extraction checks, `violations` (M5, `extract.py`).
- Amendments by 238/2026 → 168/2024, 118/2025 → 35/2024 and 36/2024,
  67/2020 → 15/2012 (same code; run in a later step once 100+123 is proven).
- CI gate "coverage must not drop below the last accepted baseline" (needs
  an accepted baseline first; added after the user accepts the first report).

## Approach

1. **Provision ids and flat export.** Map the parser tree to provision
   records (id, document, article, clause, point, parent, heading, text).
   Test on Decree 168 fixtures.
2. **Amendment command parser** (`consolidate.py`). Small tokenizer +
   grammar, not one big regex (§5.4). Input: 123/2021 Articles with their
   quoted blocks. Output: commands `(op, targets, new_text)`. Fixture tests
   from real 123/2021 excerpts; unparsed commands → manual review.
3. **Version builder.** Apply commands to 100/2019 in date order; close old
   versions at the amendment's effective date. Document validity and
   staged dates come from a `data/validity.yaml` that copies the §3.1
   tables (one source; a test checks it matches the corpus doc). Test:
   the 3-date proof from Outcome 1.
4. **References** (`references.py`). Tokenizer + grammar for internal
   references; resolve against provision ids; unresolved → manual review.
5. **Validation + report** (`validate.py`). §5.4 Structure, Temporal,
   Consolidation, References checks; write manual-review YAML and the
   coverage report. Sample 50 random records into the report for the
   spot check.
6. **Cross-check** against VBHN consolidated text (§3.1 allows it for
   cross-checking only) on the proof Article.
7. **Spot check** (user) and record precision; ship per
   `playbooks/milestone-ship.md`.

Each step: tests first, `bash scripts/check.sh` green, one commit.

## Risks And Recovery

- 123/2021 amendment phrasing varies more than the patterns expect → the
  grammar handles the common forms; the rest go to manual review and are
  counted in "amendments applied (%)", never dropped.
- Effective dates wrong → dates only come from the verified §3.1 tables; a
  test ties `data/validity.yaml` to them.
- Quoted blocks in 123/2021 mis-split (M1 tracks quotes per line) → fixture
  tests on the real quoted blocks before building versions.
- Recovery: all output is regenerated from `data/raw/` + code; revert the
  step's commit.

## Progress

- [ ] 1. Provision ids and flat export.
- [ ] 2. Amendment command parser (123/2021).
- [ ] 3. Version builder + 3-date proof.
- [ ] 4. Internal references.
- [ ] 5. `validate.py`, manual review YAML, coverage report.
- [ ] 6. VBHN cross-check of the proof Article.
- [ ] 7. User spot check; record precision; ship.

## Decisions

- 2026-12-01 (auto): M2 output is JSON under `data/processed/` and
  `data/reports/`, not Postgres — the DB arrives with `index.py` in M4;
  JSON keeps M2 free of Docker and is reversible.
- 2026-12-01 (auto): the third proof date is after 2026-05-15, where the
  expected answer is "no valid version" (100/2019 fully repealed, §3.1). It
  tests `valid_to` as well as `valid_from`.
- 2026-12-01 (auto): staged dates come from a manifest table copied from
  §3.1, not parsed from effective-date Articles. The table is already
  verified; parsing those Articles adds code for 6 rows.

## Needs your input

- [ ] 2026-12-01 — Delete the stale cache `data/processed/docx/` (10 `.docx`
  files, 2026-11-30 23:17)? No code reads it (`text.py` reads only
  `data/processed/txt/`); it is gitignored and regenerable from
  `data/raw/`. Options: (a) delete; (b) keep. Recommend (a): dead files
  confuse later steps. Blocks: nothing.
- [ ] 2026-12-01 — Partial repeals of 100/2019 by 168/2024 Art. 52
  (2025-01-01) and 336/2025 Art. 25 (2026-03-01) are not in the roadmap's
  M2 scope. Without them, 100/2019 provisions look valid until 2026-05-15,
  which gives wrong answers for dates in 2025–2026. Options: (a) add 168
  Art. 52 to M2 (336/2025 is not in the corpus, so record its repealed
  provisions by hand in `data/validity.yaml`); (b) defer to a follow-up and
  list it as a known limitation. Recommend (a): same command parser, and
  the bug it prevents is the project's core claim. Blocks: nothing until
  step 3 finishes.
- [ ] 2026-12-01 — Spot check: 50 random records against the source text
  must be checked by a person (§5.4). Options: (a) you check all 50; (b) I
  pre-check against the VBHN text and you review only mismatches + 10
  random ones. Recommend (b): saves your time and still has a human sample.
  Blocks: step 7.

## Validation

- Focused proof: fixture tests for command parser, version builder (3-date
  proof), reference parser, and each §5.4 check.
- Integration proof: full ingest over `data/sources.yaml` writes the
  coverage report; the proof Article matches VBHN at each date.
- Repository-required checks: `bash scripts/check.sh`.

## Result

Complete after implementation.
