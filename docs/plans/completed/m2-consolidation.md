# Execution Plan: M2 consolidation, versions, references, validation

Date: 2026-12-01

## Status

Completed 2026-12-01 (PR #10, squash commit `a377120`, tag `m2`)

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
- Partial repeals of 100/2019 by 168/2024 Art. 52 (2025-01-01), parsed
  with the same command parser, and by 336/2025 Art. 25 (2026-03-01),
  recorded by hand in `data/validity.yaml` because 336/2025 is not a
  corpus document.
- Effective-date Articles parsed into provision-level `valid_from` (staged
  dates); the §3.1 staged-dates table is the test oracle.
- Version builder: `valid_from`/`valid_to` per §4.2/§4.3, document
  validity from §3.1.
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
2. **Target grammar + amendment command parser** (`consolidate.py`). One
   small tokenizer + grammar for provision targets ("điểm a, b và c khoản
   2 Điều 5"), shared by amendment commands, effective-date Articles and
   references (§5.4: no single big regex). Commands: 123/2021 → 100/2019
   and 168/2024 Art. 52 → 100/2019. Effective-date Articles of all corpus
   documents → staged `valid_from`; test against the §3.1 table. Fixture
   tests from real excerpts; anything unparsed → manual review (e.g.
   168/2024 Art. 32(1)(b), which has no fixed date).
3. **Version builder.** Apply commands to 100/2019 in date order; close old
   versions at the amendment's effective date. `data/validity.yaml` holds
   only what the texts cannot give: document validity from §3.1 and the
   336/2025 Art. 25 repeal list. Test: the 3-date proof from Outcome 1.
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

- [x] 1. Provision ids and flat export (`57d4a29`).
- [x] 2. Amendment command parser (123/2021) and effective dates (`92aa057`).
      123/2021 Art. 2 → 100/2019: 80 amend, 16 insert, 10 repeal, 26
      phrase-level edits to manual review. 168/2024 Art. 52 → 100/2019: 13
      amend, 1 insert, 15 repeal, 4 phrase-level. Effective dates of all 11
      documents match §3.1, plus one row §3.1 lacks (see Needs your input).
- [x] 3. Version builder + 3-date proof (Decree 100/2019 Art. 6 at
      2021-06-01, 2023-06-01, 2025-06-01). Full corpus: 100/2019 has 1963
      provisions, 2256 versions (374 from amendments), 1 problem (the
      123/2021 typo below). 336/2025 Art. 25 repeals apply from 2026-03-01.
- [x] 4. Internal references. Resolved within the same document: 46/2016
      99.0%, 100/2019 99.4%, 168/2024 99.9%, Laws 35/36/15 and 23/2008
      100% (counts by reference edge; precision not yet measured, step 7).
- [x] 5. `validate.py`, manual review YAML, coverage report
      (`data/reports/ingest_2026-12-01.json`). 100/2019: 165 amendment
      commands, 81.2% applied (30 of 31 failures are phrase-level edits),
      0 temporal problems, 99.7% references resolved, 1 reference cycle,
      53 manual review items. Spot-check sample: 50 records, seed 20261201.
- [x] 6. VBHN cross-check (03/VBHN-BGTVT = 100/2019 + 123/2021, local
      file per SPEC §3.2 exception) on 2023-06-01, all 1894 provisions:
      before phrase edits 1814 match / 52 near / 28 differ / 1 only-VBHN;
      after 1887 match (99.6%) / 6 near (case or typo differences between
      the two official texts) / 1 differs (point l cl. 5 Art. 74: the
      123/2021 typo command, kept in manual review). Report:
      `data/reports/vbhn_check_100-2019-ND-CP_2026-12-01.json` (ids and
      statuses only). 100/2019 amendments applied: 98.3% (170/173).
- [x] 7. Spot check (`data/reports/spot_check_2026-12-01.yaml`): user
      checked 39 records (29 not confirmable by VBHN + 10 random VBHN
      matches), 11 more confirmed by the VBHN pre-check. Precision 49/50 =
      98.0% (Wilson 95% CI 89.5–99.6%); human-checked 38/39 = 97.4%
      (86.8–99.5%). Recorded in `data/reports/ingest_2026-12-01.json`.
- [x] 8. Ship per `playbooks/milestone-ship.md`: Codex branch review, then
      push and PR with the user's OK (PR #10 merged 2026-12-01).

## Decisions

- 2026-12-01 (auto): M2 output is JSON under `data/processed/` and
  `data/reports/`, not Postgres — the DB arrives with `index.py` in M4;
  JSON keeps M2 free of Docker and is reversible.
- 2026-12-01 (auto): the third proof date is after 2026-05-15, where the
  expected answer is "no valid version" (100/2019 fully repealed, §3.1). It
  tests `valid_to` as well as `valid_from`.
- 2026-12-01: Plan approved (user, Gate 1).
- 2026-12-01: Deleted the stale cache `data/processed/docx/` (user OK; no
  code read it; regenerable from `data/raw/`).
- 2026-12-01: Partial repeals of 100/2019 (168/2024 Art. 52, 336/2025
  Art. 25) are in M2 scope (user chose a), beyond the roadmap's "100 +
  123": without them 2025–2026 dates return repealed provisions.
- 2026-12-01: Staged effective dates are parsed from each document's
  effective-date Article; the §3.1 table is the test oracle (user chose a;
  matches the M1 plan decision; scales to new documents).
- 2026-12-01: Spot check: the agent pre-checks the 50 samples against VBHN;
  the user reviews mismatches plus 10 random samples (user chose b).

- 2026-12-01: 336/2025 is added to the manifest as an amendments-only
  source; only its Art. 25 (repeals in 100/2019) is used, its own
  provisions stay out of the answer corpus (user chose a).
- 2026-12-01 (auto): parser joins lines inside a quotation with a newline
  (not a space) so quoted amendment text re-parses into clauses and points;
  M1 corpus counts unchanged.
- 2026-12-01 (auto, superseded the same day): phrase-level edits were left
  to manual review. The VBHN cross-check showed they change fine amounts
  (e.g. 123/2021 Art. 2 cl. 34(m): Art. 17 cl. 2 from 300–400k to 800k–1m
  VND), so they are now applied: the old phrase is replaced in the target
  or its units; a phrase not found goes to manual review.
- 2026-12-01: SPEC §3.2 exception (user chose 1): a VBHN missing from all
  official portals may come from thuvienphapluat.vn for local cross-check
  only; never committed, reports keep ids and statuses only. SPEC v0.10.
- 2026-12-01 (auto): whole-document end dates set by non-corpus documents
  live in the manifest as `effective_to` (46/2016, 100/2019, 23/2008), not
  in a separate `data/validity.yaml`; one place for document metadata.
- 2026-12-01 (auto): an amend whose quoted text does not restate exactly
  its targets is not applied and goes to manual review. Found because
  123/2021 Art. 2 cl. 26(k) reads "Sửa đổi l khoản 5 Điều 74" (missing
  "điểm"), which otherwise replaced all of clause 5 with one point.
- 2026-12-01 (auto): a command with some missing targets still applies to
  the others; each missing target is a reported problem.
- 2026-12-01 (auto): the date of a command is its amending document's
  start, or a staged date set on the command's own provision.

- 2026-12-01: 336/2025 manifest entry added (role amendments-only,
  source_url given by the user, 28 Articles by a raw docx heading scan).
  100/2019 now has 173 amendment commands, 80.9% applied. 336/2025 Art.
  25(5) repeals point c cl. 6 Art. 28, already repealed by 168/2024: an
  overlap in the official texts, reported in manual review.
- 2026-12-01: SPEC §3.1 gets the 36/2024 Art. 88(2) staged-date row and the
  336/2025 role note; SPEC v0.9 (user chose a).
- 2026-12-01: Spot check follows (b): the user downloads an official VBHN
  of Decree 100/2019 (as amended by 123/2021); the agent pre-checks the 50
  records against it; the user reviews mismatches plus 10 random records.
- 2026-12-01 (auto): Codex branch review (`/codex:review --base main
  --wait`, 11 findings) checked against the code; all 11 reproduced.
  Fixed, each with a regression test that fails on the old code: a
  provision with no fixed start (168/2024 Art. 32(1)(b)) gets no version;
  `article_text` shows units staged before their Article; same-day edits
  leave one version (removes 3 empty intervals in 100/2019); "Luật này"
  is this law (about 230 false "other document" items leave the review
  queues of 15/2012, 23/2008, 35/2024, 36/2024; laws still 100% resolved); Articles
  amending documents outside the corpus are not exported (123/2021 Arts.
  1, 3; 67/2020 Art. 2); an insert whose parent is missing is reported;
  a phrase missing in one of several targets is reported for that
  target; the spot-check sheet keeps grades only for unchanged records
  and `--spot-check` refuses a sheet that grades another sample; a fresh
  sheet with no VBHN pre-check needs every grade; structure % counts
  Articles with problems, Article coverage is reported apart.
- 2026-12-01: VBHN matches no longer count as correct (they confirm text on
  one day, not validity dates). User chose (b): a person grades all 50
  records; the VBHN status stays on the sheet as a hint
  (`vbhn_precheck_match` in the report). Supersedes the 10-record audit.

## Needs your input

- [x] 2026-12-01 — VBHN of Decree 100/2019: user downloaded 03/VBHN-BGTVT
  from thuvienphapluat.vn (no official portal had it); used under the SPEC
  §3.2 exception above.
- [x] 2026-12-01 — Spot check filled by the user (38 ok, 1 wrong);
  precision recorded.
- [x] 2026-12-01 — Answered (a): stays in manual review, listed as a known
  limitation; no SPEC change. Law 15/2012 Art. 141(1) starts "the provisions on
  administrative measures decided by the People's Court" on 2014-01-01, a
  topic, not a list of Articles (spot-check record #28, Art. 111). The
  parser now flags it to manual review instead of silently using
  2013-07-01. Options: (a) leave it in manual review and list it as a
  known limitation (affects only 2013-07-01..2013-12-31, before any traffic
  question the product targets); (b) add a hand-checked list of the Law's
  court-measure Articles with `valid_from` 2014-01-01 and add the row to
  SPEC §3.1. Recommend (a): no traffic-fine question falls in that window
  and the list needs legal judgment per Article. Blocks: nothing.
- [x] 2026-12-01 — Codex branch review run by the user (`--wait`; the
  `--background` run died with its launcher). Findings fixed above.
- [x] 2026-12-01 — Answered (b): grade all 50 spot-check records.
- [x] 2026-12-01 — User graded the 24 records: 3 wrong. Causes, checked
  by the agent: #23 168/2024#D21.K2.d keeps no end date because 238/2026
  amendments are not consolidated (deferred chain, source in corpus);
  #27 15/2012#D131.K8 has the topic-exception start (known limitation,
  user choice (a)) and no end date because 67/2020 amendments are not
  consolidated (deferred chain); #25 15/2012#D38.K3 is repealed by Law
  88/2025 from 2025-07-01 per the user, a document not in the manifest
  (missing source, not an engine fault; corpus.md lists the relation).
- [x] 2026-12-01 — #14 (100/2019#D66, a title-only amendment) lost its
  grade: the sheet now shows `heading`, which holds the amended title
  (agent checked it equals the 123/2021 Art. 2 cl. 24(a) quote). User
  re-grades it, then the agent runs `--spot-check`. Blocks: precision.

## Validation

- Focused proof: fixture tests for command parser, version builder (3-date
  proof), reference parser, and each §5.4 check.
- Integration proof: full ingest over `data/sources.yaml` writes the
  coverage report; the proof Article matches VBHN at each date.
- Repository-required checks: `bash scripts/check.sh`.

## Result

2026-12-01, after the Codex review fixes and the full re-grade. Roadmap
§13 M2 "done when":

- Consolidated text of one Article at 3 dates: Decree 100/2019 Art. 6 on
  2021-06-01 (original), 2023-06-01 (as amended by 123/2021), 2025-06-01
  (none: repealed by 168/2024 Art. 52). Test
  `test_article_6_of_decree_100_at_three_dates`.
- Coverage report generated: `data/reports/ingest_2026-12-01.json`.
  100/2019: 1963 provisions, 2323 versions, 173 amendment commands, 98.3%
  applied; references resolved 99.7% (168/2024 99.9%, Laws 100%).
- Spot-check precision recorded: 94.0% (47/50, all graded by a person,
  95% CI 83.8–97.9%). Amended versions 20/20, references 15/15, original
  versions 12/15. The 3 wrong are all original versions whose later
  changes come from deferred chains (238/2026, 67/2020) or a document not
  in the manifest (88/2025); none is an error in an applied amendment.
- VBHN cross-check (03/VBHN-BGTVT, 2023-06-01): 1887/1894 provisions match
  exactly (99.6%); the rest are case or typo differences between the two
  official texts, and the one 123/2021 typo command.
- `bash scripts/check.sh`: ruff clean, 67 tests pass, mypy clean.

Limitations:

- No baseline: first measurement of every number above.
- Amendments by 238/2026 → 168/2024, 118/2025 → 35/36/2024 and 67/2020 →
  15/2012 are not consolidated (238/2026 writes each Article as one
  command, which `amended_document` does not detect yet).
- Topic-based staged dates (15/2012 Art. 141(1)) stay in manual review;
  168/2024 Art. 32(1)(b) ("per the environmental law") has no version
  until its start is set by hand.
- Law 88/2025/QH15 (amends 15/2012, repeals its Art. 38 from 2025-07-01)
  is not in the manifest, so 15/2012 versions miss its changes (spot
  check #25). User chose (a): add it with the 67/2020 → 15/2012 chain.
- 118/2025 Arts. 1–6, 9–10 (amending laws outside the corpus) are still
  exported: their titles name laws, not numbers, so `amended_document`
  cannot tell them apart; same fix as the deferred 118/2025 chain.
- References: only same-document targets are resolved; precision of
  references rests on 15 human-checked records.
- Phrase insertions ("Bổ sung cụm từ ... vào sau") can misplace a ";"
  (100/2019 Art. 74 cl. 5 a).

Follow-up:

- M5 numeric checks: the official texts contain malformed amounts —
  "12.000.0000" (123/2021 Art. 2, new cl. 7a Art. 23 and cl. 8a Art. 24),
  "12.0000.0000" and "20.000.0000" (100/2019); and "Ð" (U+00D0) for "Đ" in
  100/2019 Art. 73 cl. 5. Extraction must flag these, not parse them.
- Consolidate the deferred amendment chains above; add Law 88/2025/QH15
  to the manifest at the same time.
- CI gate "coverage must not drop below the last accepted baseline" once
  the user accepts this report as the baseline.
