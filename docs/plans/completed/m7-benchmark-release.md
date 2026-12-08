# Execution Plan: M7 Full Benchmark, HuggingFace Release, README and Blog

Date: 2026-12-07

## Status

Completed 2026-12-08 (PR #28, squash commit 4e5ebd6; PR #29, 8d41b87; tag `m7` on
8d41b87). Dataset public at `tientien123/LuatGT-TemporalQA`; its three files match
`dist/hf/` byte for byte. Blog publishing is left to the user.

## Outcome

Roadmap §13 M7 "done when": the benchmark `LuatGT-TemporalQA` is public on
HuggingFace and the README has the results table. Concretely:

- `eval/data/luatgt-temporalqa-v2.jsonl`: 300 human-reviewed questions in
  the §11.1 group counts (A 100, B 80, C 40, D 50, E 30), dev ~200 /
  test ~100, ≥ 20% `style: colloquial`, validator 0 problems.
- The served system (E9) answers the M6b known gap correctly ("xe máy vượt
  đèn đỏ" cites 168/2024 D7.K7.c, not D7.K4.c), with a regression probe.
- One test run per chosen configuration on test v2; README results tables
  (overall, per group A–E, colloquial) regenerated from those runs.
- Dataset public on HuggingFace with a dataset card (schema, groups,
  splits, license, sources, limitations).
- README: demo GIF of the public SPA; links to the dataset and blog post.
- Technical blog post drafted in `docs/blog/`.

## Context

- Authority: [roadmap §13–16](../../roadmap.md),
  [evaluation §11](../../product/evaluation.md) (groups, schema, split,
  CIs, colloquial share, run records),
  [stack-deployment](../../architecture/stack-deployment.md).
- Current data: `eval/data/luatgt-temporalqa-v1.jsonl`, 179 questions
  (A 60, B 47, C 24, D 30, E 18; dev 117 / test 62; 36 colloquial =
  20.1%), pinned "today" 2026-12-02. Gap to §11.1: A +40, B +33, C +16,
  D +20, E +12 = 121.
- Dataset pipeline (M3): `eval/draft.py` → user review in
  `eval/data/drafts/review.md` → `eval/build_dataset.py` →
  `eval/lint_dataset.py` → `eval/split.py` → `eval/validate_dataset.py`.
  `build_dataset` resets `split` to dev; `split.py` splits by provision
  family, so no clause lands in both splits.
- M6b result: answer-quality gaps moved to M7 by the user (2026-12-07,
  B3): wrong Point cited for motorbike red light, unrelated `structured`
  records. M5 limitation: "vượt đèn đỏ" once matched the railway-crossing
  D47.K5.
- Faithfulness / G-Eval (§11.2, §11.5) were deferred in M3 and never
  built; see Needs your input #4.
- Tools on this machine: Playwright (`web/`), `gh`; no ffmpeg, no Pillow.

## Scope

In scope:

- Vehicle-filter / citation fix for the M6b gap, with regression probes.
- Dataset v2 tooling: top-up drafting by group quota, split that freezes
  every v1 assignment, validator check for the §11.1 counts.
- Drafting run, human review (user), build, lint, split, validate.
- Dev runs, then one test run per configuration; README tables.
- HF export (dataset card + files), demo GIF, blog draft, SPEC §13/§15/§16
  updates.

Out of scope:

- Latency work (warm p95 14–16 s vs §1.5 ≤ 8 s; M6b Follow-up), global
  daily ask cap, Playwright in CI, other M6b follow-ups.
- M8 rule–sanction links (E4b).
- New corpus documents.

## Approach

Order: system fix first (so the final test table measures what is
served), dataset tooling while the user reviews, test runs last, then the
release artifacts. Risk tier high (gold data, splits, reported numbers):
Test-author writes the tests before code for steps 2–3; independent
review per step; Skeptic on the branch (same vendor, labelled "not
cross-vendor checked").

1. **Answer-quality fix** (route fix-defect). Add probes (new
   `eval/data/probes-m7.jsonl`) for motorbike red light → D7.K7.c and the
   railway-crossing confusion; run `eval/probe.py` to show them fail;
   trace the root cause (vehicle filter in `src/luatgt/retrieval/`,
   records attached in `src/luatgt/generation/`); fix once; E9 dev rerun
   shows no metric drop outside CI vs the M6a E9 dev run.
2. **Split that freezes v1** (`eval/split.py`): new `--keep <v1 file>`
   keeps each v1 id's split; a new item joins its provision family's split
   if that family exists, else it is assigned stratified by group toward
   dev ~200 / test ~100 (test needs +38: A 13, B 10, C 4, D 7, E 4).
   `validate_dataset.py` gains a `--counts` check for the §11.1 totals.
3. **Top-up drafting** (`eval/draft.py`): `--quota A=46,B=38,C=19,D=23,E=14`
   (~15% spares to drop bad drafts) and `--exclude <v1 file>` so no v1
   question or gold provision set is redrafted. Same pin `--current
   2026-12-02`, prompt `draft-v1` and drafting model as v1. Output
   `eval/data/drafts-v2/` with `review.md`.
4. **Human review (user)**: review every v2 draft; write the extra
   colloquial questions (#2). The agent lints and lists flags.
5. **Build v2**: `build_dataset` (v1 + reviewed v2) → `lint_dataset` →
   `split --keep` → `validate_dataset --counts`. Writes
   `luatgt-temporalqa-v2.jsonl`; v1 stays frozen.
6. **Runs**: E9 and B1 on dev v2 as a sanity check; then exactly one test
   run per configuration chosen in #3; run records per §11.4. Token cost
   estimated from a 5-question dev run before the test runs.
7. **README**: regenerate the result tables with `eval/report.py` from the
   v2 test runs; v1 rows kept and labelled "v1" if #3 is (b).
8. **HF release**: `eval/export_hf.py` writes `dist/hf/` (dev/test JSONL,
   dataset card `README.md` with YAML header, license, sources, citation).
   Upload by the user (HALT): the exact `hf upload` command is printed.
9. **Demo GIF**: Playwright script on the public URL (API warmed first)
   records ask → answer → citation panel; converted to
   `docs/media/demo.gif` (< 5 MB) with the tool chosen in #5.
10. **Blog post**: `docs/blog/` draft: problem, temporal model, ablation
    headline (B1 vs E3 on groups B/C), what failed, cost, latency.
11. **SPEC + docs**: §13 M7 done; §15 Q4 (license) answered; §16 CV
    bullets with measured numbers; changelog v0.15; README links.
12. **Ship**: branch review (Skeptic), `playbooks/milestone-ship.md`, PR
    (HALT for push/PR/merge), tag `m7` after merge with the user's OK.

## Risks And Recovery

- Human review (~140 drafts + colloquial) is the bottleneck: steps 1–3
  and the tooling of 8–10 run before it ends.
- New items leak across splits: `split --keep` assigns by provision
  family, the validator checks no clause in both splits; tests first.
- Test split reuse: one run per configuration on v2 test; any rerun is
  logged in Decisions with its reason.
- Eval cost: estimated before the test runs (#3).
- License or redistribution of quoted legal text: the card states the
  status chosen in #1; nothing is uploaded before #1 is answered.
- Recovery: one commit per step on `feat/m7-benchmark-release`; v1 data
  and reports are never modified; the user can make the HF dataset
  private or delete it.

## Progress

- [x] 0. Branch `feat/m7-benchmark-release` from `origin/main` (898a5eb);
  this plan.
- [x] 1. Answer-quality fix + probes. Diagnosis 2026-12-07 (scratchpad
  script, int8 models, probes-m6a-vehicle, 10 questions): the gold is in
  the 30 candidates for all 10 (rank ≤ 3); reranked by the question it
  falls to rank 14/11/5/4 for P01–P04 (P01, P02 leave the top 5); reranked
  by the understood rewrite or by max(question, rewrite) it is rank 1 for
  10/10. Root cause: `rerank_scored(question, …)` in `Pipeline.answer`.
  Fix: `Pipeline.rerank_with` (question | rewritten | max), new config
  E10 = E9 + the variant dev picks; the API serves E10. Risk: rewrite
  scores sit near 1.0, so group E refusal (top score < 0.5) is checked on
  dev before picking. Test-author: `test/m7-step1`.
  Dev vs `E9-dev-20261204T144254Z` (paired bootstrap): `rewritten`
  (`E10-dev-20261207T125835Z`, clean 4a5b350) no slice below 0; citation
  P +0.02 [0.00, 0.03]; refusal P 0.92 → 1.00, group E refusal 12/12
  unchanged (threshold 0.5 holds); colloquial MRR −0.07 [−0.13, 0.00].
  `max` (`E10-dev-20261207T132514Z`): C fine acc. −0.07 [−0.20, 0.00],
  all −0.02 [−0.06, 0.00]. Picked `rewritten` (E10_RERANK_WITH). Live
  probes (`probes-20261207T134707Z.json`, int8 API pipeline): E9 8/10,
  E10 10/10 — P01 now 100/2019 D6.K4.e, P02 168/2024 D7.K7.c.
- [x] 2–3 tooling. Test-author (Sonnet) suites first: `test/m7-step1`
  7e1b169 (25 tests; 23 fail at d70acbd), `test/m7-steps2-3` ee33cdc
  (18; 14 fail). Built 4a5b350 (E10, `rerank_with`) and 0edcdaa (`split
  --keep`, `validate --counts`, `draft --counts/--exclude` + 16 new trap
  topics for E, `build --base`); all pass. Independent review (Sonnet, not
  cross-vendor checked): 0 high; 2 medium (refusal threshold under E10 —
  checked on dev in step 1; E1–E9 pin — already tested, dismissed); 5 low,
  3 fixed in 590a30b (v1 overwrite guard, `--rerank-with` E10 only, v2
  trap shortcut comment), 2 left (lazy import cost; B pool can repeat a
  pid within a batch — pre-existing, checked in the review sheet).
- [x] 3. Drafting run 2026-12-07: `eval/data/drafts-v2/` 140 drafts
  (A46 B38 C19 D23 E14, ids A061…E032), 0 problems, no id clash with v1,
  no gold set repeated within the batch.
- [x] 4. Human review (user), 2026-12-07: 140 drafts reviewed (none dropped), 30 colloquial written.
- [x] 5. Build, lint, split, validate v2, 2026-12-07: `luatgt-temporalqa-v2.jsonl` 316 samples (A106 B85 C40 D53 E32; 66 colloquial), dev 211 / test 105 (A35 B28 C13 D18 E11, colloquial 23), seed 0; lint 54 flags, 0 open; validator 0 problems with `--counts A=106,B=85,C=40,D=53,E=32`; the 179 v1 samples are identical in v2.
- [x] 6. Dev sanity runs; test runs.
  Dev v2 2026-12-08 (gitignored records `E10-dev-20261207T154440Z`, `B1-dev-20261207T191612Z`):
  E10 fine 0.88 (v1 dev 0.94), B 0.95, C 0.48 (v1 dev 0.87), refusal P/R 0.71/0.95; B1 fine 0.37.
  Anomaly, test runs **held** (#8): all 12 new dev C questions score 0. The 15 v1 C questions
  name the period ("từ năm 2020 tới giờ") and still pass 13/15; the new ones say only "hiện nay
  (và trước đây)", the system answers the current fine and "trước đây KHÔNG TÌM THẤY" or invents
  the old amount (C033). 6 of the 8 false refusals are these C answers. ~56 s per question.
  Caveat: that E10 run lacked `--onnx int8 --refuse-below 0.5` (torch reranker, no threshold), so
  it is superseded. 2026-12-08: #8 answered (b), E11 added (0f9371a; Test-author suite
  `tests/test_m7_e11.py`); live probe: 12/12 new dev C questions get intent compare_over_time,
  20/20 A get fine_lookup. E10 and E11 dev rerun with the served flags; stop after dev (user).
  Dev v2 with served flags (`E10-dev-20261207T235635Z`, `E11-dev-20261208T002713Z`, ~9 s/q):
  E10 fine 0.89, C 0.52, refusal P 0.70; E11 fine 0.91, C 0.67, refusal P 0.95. Paired E11−E10:
  C fine +0.15 [0.04, 0.30], A −0.03 [−0.07, 0.00] (A044, A075: intent fine_lookup, so the E11
  path is not taken; chat nondeterminism), C temporal precision −0.30 (old versions retrieved
  for an as_of of today; the same artifact as the v1 C questions). New C: 4/12 scored correct,
  and the 5 of the 8 failures read by hand (C026, C028, C032, C033, C040) state the gold amounts; they fail `periods_correct` because
  they list today's fine first (order) or add the 2016–2019 period of Decree 46/2016 (in the
  corpus, not in the gold). Held for #9.
  #9 (a) done (16b652c, Test-author suite `tests/test_m7_periods.py`); no stored v1 test score
  changes. Rescored dev: E10 fine 0.89 (C 0.52), E11 0.95 (C 0.93, A 0.96, refusal P 0.95);
  paired E11−E10: all +0.06 [0.02, 0.11], C +0.41 [0.22, 0.59], A −0.03 [−0.07, 0.00]. Stopped
  before the test runs (user).
  Period label (user, 2026-12-08): `as_of_until` + "Áp dụng từ ngày … đến ngày …" (c937f2c,
  Test-author suites `tests/test_m7_period_label.py`, `web/src/periodLabel.test.tsx`).
  Test v2 once, 2026-12-08, commit 9496940 (`*-test-20261208T*`): fine B0 0.26, B1 0.34, E3 0.87,
  E5 0.89, E11 0.93; B: B1 0.29 → E3 0.89 (+0.61 [0.43, 0.79]); C: E11 0.92 vs E5 0.62 (+0.31
  [0.08, 0.54]). Records say `dirty`: only untracked dev run folders under eval/reports/.
  Skeptic branch review 2026-12-08 (Sonnet, not cross-vendor checked): no high finding. Medium:
  `periods_correct` checks amount order, not attribution (an answer labelled "hiện nay" with the
  old amounts, in forward order, passes; also true before M7); the 12 E11 test C answers scored
  right were read by hand, all attribute correctly; README/blog wording fixed. Low: blog refusal
  claim was dev-only (fixed); run.json has no `compare_period` field (config name + commit
  identify it); scorer and E11 both came from dev reads, test ran after both (01:15Z < 01:20Z).
- [x] 7. README result tables (c80e579: v2 tables, v1 kept below, E11 served). Tooling done 2026-12-07: `eval/readme_tables.py RUN_DIR...` (12 Test-author tests; refuses mixed split or dataset sha); reproduces the v1 README rows of B0, B1, E3, E9 exactly. Left: run on the v2 test runs.
- [x] 8. HF export + card; user uploads (done 2026-12-08, public, files match the export). Tooling done 2026-12-07: `eval/export_hf.py` (11 Test-author tests); dry run on v1 gives 117 dev / 62 test and a card that parses. 2026-12-08: exported v2 to `dist/hf/` (316). Left: user upload (#7).
- [x] 9. Demo GIF, 2026-12-08: `docs/media/demo.gif` (994 KB, 18 s at 1.6x; the repo caps files at 1 MB) recorded by `web/e2e/demo.spec.ts` on the deployed E11 site (comparison question → period label → source panel). Planned: after merge + deploy (the site serves E9 until then): a Playwright spec with
  `video: "on"` on the public URL (warm `/api/health` first) asks an example, waits for the
  answer, opens a citation; `ffmpeg -i video.webm -vf "fps=10,scale=900:-1" docs/media/demo.gif`
  (ffmpeg is installed); keep < 5 MB; link it in README.
- [x] 10. Blog draft (32fc8d1: v2 numbers, E11 section; user publishes). Skeleton 2026-12-07: `docs/blog/temporal-rag-vietnamese-traffic-law.md` with v1 numbers; `[v2]` marks wait for step 6.
- [x] 11. SPEC/README updates (v0.16 E11, §11.2 scorer, US-03 AC3, api-ui `as_of_until`; roadmap §16 numbers 9748ed2; §13 M7 stays open until the dataset is public). Done 2026-12-07: §11.3 E10 row, §15 Q4 answered, changelog v0.15. Left: §13 M7 done, §16 numbers, README (E10 served, links).
- [x] 12. Branch review (Skeptic), PR #28 + #29 merged, tag `m7`.

## Decisions

- 2026-12-07 (user): keep 316 samples, not trim to the plan's exact
  A100 B80 C40 D50 E30 — SPEC §11.1 says "target ~300"; no reviewed
  question is discarded.
- 2026-12-07 (auto): drop C029, C037, C043 — each cites one clause v1
  has in test and one v1 has in dev, so either split leaks (§11.4);
  found by `split --keep`.
- 2026-12-07 (user): lint triage applied — 16 questions reworded (fine
  only, children exceptions, C028 alcohol limits), 17 flags accepted in
  `eval/data/lint-accepted.txt` (C041's gold checked: Decree 123/2021
  moved the act to D16.K6.a from 2022-01-01); gold ids and answers
  unchanged.

- 2026-12-07 (auto): new file `luatgt-temporalqa-v2.jsonl`, v1 frozen —
  M3–M6 reports must stay reproducible.
- 2026-12-07 (auto): v2 drafts use the v1 pin (2026-12-02), prompt and
  drafting model — one benchmark, one reference date; corpus unchanged.
- 2026-12-07 (auto): fix the M6b answer gap before any test run — the
  table must describe the served system.
- 2026-12-07 (auto): the fix becomes a new config E10 (served), not a
  change to E9 — E9's v1 numbers stay reproducible; SPEC §11.3 gains an
  E10 row in step 11 (as E8/E9 were added in M6a). Test runs (#3) use
  E10 in place of E9 as "the served system".
- 2026-12-07 (auto): E10 reranks with the rewrite (`rewritten`), not
  `max` — dev shows no loss vs E9 and better refusal precision; `max` lost
  on group C. Group E refusal unchanged, so REFUSE_BELOW stays 0.5.
- 2026-12-07 (auto): cost measured from `E9-dev-20261204T144254Z`
  run.json: 226 calls, 263k prompt + 17k completion tokens for 117
  questions ≈ $0.67 at gpt-4.1 list price, so a 100-question test run
  of E7–E10 is ≈ $0.6, not $2 as estimated in #3.
- 2026-12-07 (auto): latency and other M6b follow-ups stay out of M7 —
  not in roadmap §13 M7.
- 2026-12-07 (user): plan approved; Needs-your-input #1–#6 answered as
  recommended: CC BY 4.0 (card states quoted legal text is official state
  text, IP Law Art. 15); user writes ~30 colloquial questions (A, B, E);
  test runs for B0, B1, E3, E5, E9 only, other rows stay v1 and are
  labelled; Faithfulness/G-Eval not measured, moved to M8; user installs
  ffmpeg; blog in English for dev.to or Medium. #7 still open.

## Needs your input

- [x] 2026-12-07 — **#1 (answered: recommended) Dataset license (SPEC §15 Q4).** Publishing on
  HuggingFace needs a license, and gold answers quote fines from the
  decrees. Options: (a) CC BY 4.0 for questions/answers; the card says the
  quoted legal text is official state text, not protected (IP Law
  Art. 15); (b) CC BY-NC 4.0 — blocks commercial reuse; (c) do not
  publish — M7 "done when" is not met. Recommend (a): SPEC already
  proposes it and it is the norm for benchmarks. Blocks: step 8.
- [x] 2026-12-07 — **#2 (answered: recommended) Colloquial questions.** At 300 questions, 20% is
  60; v1 has 36. In M3 you wrote them yourself. Options: (a) you write
  ≥ 24 more (39 reaches 25%, the middle of §11.4's 20–30%); (b) the LLM
  drafts colloquial rewrites and you review — faster, but §11.4 wants
  them hand-written to avoid lexical leakage. Recommend (a), ~30, spread
  over groups A, B, E. Blocks: step 5 (not steps 1–3).
- [x] 2026-12-07 — **#3 (answered: recommended) Which configurations get a test run (cost).** Each
  run is 100 test questions; E7–E9 make 2–3 LLM calls per question. Rough
  Azure OpenAI cost (gpt-4.1, to be measured in step 6): ~$0.8 per
  single-call run, ~$2 per E7–E9 run. Options: (a) all 11 (B0–E9), ≈ $12,
  one consistent v2 table; (b) the headline five B0, B1, E3, E5, E9,
  ≈ $6, other rows stay as v1 and are labelled so. Recommend (b): covers
  the core hypothesis (B1 vs E3) and the served system at half the cost.
  Blocks: step 6.
- [x] 2026-12-07 — **#4 (answered: recommended) Faithfulness and G-Eval (SPEC §11.2, §11.5).**
  Never built (deferred in M3, not done in M5). Options: (a) build in M7:
  DeepEval faithfulness + judge calibration on ~30 human-graded answers
  (another review task for you); (b) leave out, README and §11 say "not
  measured", move to M8. Recommend (b): M7 "done when" does not need it
  and your review time goes to the dataset. Blocks: nothing unless (a).
- [x] 2026-12-07 — **#5 (answered: recommended) Tool for the demo GIF.** Neither ffmpeg nor
  Pillow is installed. Options: (a) you run `winget install ffmpeg` once;
  the agent converts Playwright's video; (b) add Pillow to the `dev`
  group and build the GIF from screenshots (choppier). Recommend (a): no
  repo dependency, smoother GIF. Blocks: step 9.
- [x] 2026-12-07 — **#6 (answered: recommended) Blog post: language and venue.** Options: (a)
  Vietnamese on Viblo; (b) English on dev.to or Medium (better for a CV);
  (c) both, English first. The agent writes the draft in the repo; you
  publish (HALT). Recommend (b). Blocks: step 10.
- [x] 2026-12-07 — **#7 (answered: `tientien123`) HuggingFace account.** Which account or org owns
  the dataset (`<owner>/LuatGT-TemporalQA`)? You log in with
  `hf auth login` yourself; the agent never sees the token. Blocks: the
  upload in step 8.
- [x] 2026-12-08 — **#8 (answered: b, as E11; stop after dev) New group C questions with no past period.** All 16 new C
  questions (12 dev, 4 test) ask "hiện nay và trước đây" with no date; E10 answers only the current
  version, so they all score 0 and group C drops 0.87 → 0.48 on dev. The test split runs once, so
  this is settled first. Options: (a, recommended) reword those questions to name the period
  ("từ năm 2020 tới nay ..."), as the v1 C questions do; gold answers unchanged; rebuild, rerun
  dev, then test. Cheap, keeps E10 as tuned. (b) treat it as a system gap: make query understanding
  map "trước đây" to the previous version, then rerun dev for E10 (and E9/E5 rows go stale). Better
  product, larger change, new code review. (c) keep as is and report it as a known limit; group C
  test numbers will look poor. Blocks: step 6 test runs, and 7, 10, 11, 12 after it.
- [x] 2026-12-08 — **#9 (answered: a) Group C scoring of correct answers.** `periods_correct`
  (eval/metrics/answer.py) needs the amounts in the gold's chronological order and no extra
  period. E11 answers "hiện nay … trước đây" with today first, and sometimes adds Decree 46/2016
  (2016–2019), which the 2020-start gold omits. Options: (a, recommended) score each gold period
  by its start date in any order, and ignore periods that end before the gold's first start;
  applied to every config by rescoring, a metric change recorded in §11.2; (b) extend the 16
  gold answers to 2016; (c) keep the metric and report the gap. Blocks: test runs.

## Validation

- Focused proof: Test-author suites for `split --keep`, `--counts`,
  `--quota/--exclude`; probes fail before and pass after step 1.
- Integration or end-to-end proof: `validate_dataset --counts` 0 problems
  on v2; test run records in `eval/reports/`; HF dataset page shows both
  splits; GIF renders in the GitHub README.
- Repository-required checks: `bash scripts/check.sh`; CI green on the PR.

## Result

2026-12-08: merged, deployed, dataset public, demo GIF in README.

- Verified: dataset v2, 316 questions, validator 0 problems, no clause in both splits.
  Test v2 run once: fine accuracy B1 0.34 → E11 0.93; B point-in-time 0.29 (B1) → 0.89
  (E3); C 0.92 (E11) vs 0.62 (E5). `bash scripts/check.sh`: 887 passed, 12 skipped; ruff and
  mypy clean. Web: 54 Vitest tests, build and lint pass.
- Limitations: `periods_correct` checks amount order, not attribution (hand-checked on the
  E11 test C answers); E10 has no test run; E11 answers "not found" on 3 test questions it
  had context for; the new period label was not checked in a browser.
- Follow-up: blog publishing (user; two TODO figures); wrong "not found" answers with the
  clause in context; commit run folders before launching test runs (`dirty` records).
