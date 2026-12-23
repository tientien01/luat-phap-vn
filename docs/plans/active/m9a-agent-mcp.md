# Execution Plan: M9a Agent + MCP

Date: 2026-12-17

## Status

Active

## Outcome

Questions with several violations, or comparing periods, are answered by a
tool-calling agent that is measurably better than `/api/ask` on them, without
regressing the rest of the benchmark; the same tools are usable from any MCP
client. Product spec: [SPEC §17](../../product/agent.md).

## Context

- Spec: [§17 Agent & MCP](../../product/agent.md), US-10 and US-11
  ([user stories](../../product/user-stories.md)), §9–10
  ([API & UI](../../product/api-ui.md)), §11.4 and §11.6
  ([evaluation](../../product/evaluation.md)), §13 ([roadmap](../../roadmap.md)).
- Loop design: [decision 0005](../../decisions/0005-custom-agent-loop.md).
- Code facts (read-only scan, 2026-12-17): `Pipeline.answer`
  (`src/luatgt/generation/generate.py:213`), `question_period`
  (`src/luatgt/retrieval/temporal.py:75`), `Store.violations`
  (`src/luatgt/db/store.py:161`), `PgStore.history` (`store.py:143`),
  `ChatModel` (`src/luatgt/llm/__init__.py:20`, chat and stream only, Azure
  only), `verify` (`src/luatgt/generation/verify.py:85`). No tool calling, no
  conversation state, no multi-violation questions in the v2 benchmark, no
  per-stage latency split recorded.

## Scope

In scope:

- Six agent tools with one envelope; step 0 tool-sufficiency check.
- Benchmark v3 group F (80 questions).
- Tool calling in `ChatModel`; own state-machine loop with budgets, guards,
  fallback.
- Router intents in `/api/ask`; `POST /api/agent`; SSE step events.
- MCP server (stdio + `/mcp`) with protections and contract/security tests.
- Eval: three model configurations, comparisons, per-stage latency breakdown.
- SPA agent view; Playwright e2e.

Out of scope:

- Multi-turn and clarifying questions (M9b).
- Aggravating/mitigating circumstances, repeat offences, "usual fine".
- M10 and the Serving Lab (own plans later).

## Approach

Each step ends with its own proof. Step 1 runs in parallel with step 2.

0. Spec, SPEC v0.21, this plan, decision 0005.
1. Benchmark v3: generator script → 80 candidate questions → maintainer review
   against official text → dev 40 / test 40.
2. Tool layer (`src/luatgt/agent/tools.py`): envelope, Pydantic arguments,
   six tools; confirm the multiple-violation rule and the "usual fine" rule
   in Law 15/2012 and Law 88/2025 from the corpus; step 0 on 20–30 dev
   questions (group C + F) with scripted ideal sequences.
3. MCP server (`src/luatgt/mcp/`): stdio and Streamable HTTP, read-only DB
   role, Origin check, rate limit, bounded arguments; demo with a local client.
4. Agent loop (`src/luatgt/agent/loop.py`): tool calling in `ChatModel`,
   state machine, budgets, number guard, verify, fallback, tracing spans;
   fault-injection suite.
5. Router and API: new intents, `/api/agent`, routing in `/api/ask`, SSE step
   events.
6. Eval: dev tuning, then one test run per configuration (gpt-4.1,
   gpt-4.1-mini, hybrid); comparisons of §11.6; per-stage latency on Azure;
   results in `docs/results.md`.
7. SPA: steps block, status region, table with total, badge, highlighted
   amounts; Playwright e2e against a mocked API.
8. Deploy, HF v3 release, README, PR (each with the user's OK).

### Step 1 detail: benchmark v3 group F (2026-12-23)

Scout map of the v2 pipeline: `eval/draft.py`, `schema.py`, `build_dataset.py`,
`lint_dataset.py`, `validate_dataset.py`, `split.py`, `export_hf.py`. Blockers it
found: closed `GROUPS` enum (`schema.py:11`), strict fields (`:42-45`),
`round(n/3)` test rule (`validate_dataset.py:84-91`, `split.py:62-68`) against
40/40, A–E lists in `export_hf.py:25-31` and `eval/tests/test_smoke_eval.py:47`.

Design:

- Source of combinations: `data/processed/violations.jsonl` (offline), vehicle
  `motorbike` or `car`, individual fine present, no residual rows ("trừ các
  hành vi"), at most one row per clause and per exclusive topic (speed,
  alcohol) in one question.
- Periods and as_of: 46/2016 [2016-08-01, 2020-01-01), 100/2019 [2020-01-01,
  2022-01-01), 100/2019 as amended [2022-01-01, 2025-01-01), 168/2024
  [2025-01-01, 2026-08-15), 168/2024 as amended by 238/2026 [2026-08-15, now].
  Per split 44 drafts: periods 3/5/8/12/16, violations k=2/3/4 as 18/18/8,
  vehicle half and half, style legal/colloquial half and half. Past periods
  state their date; the current period may omit it (as_of = `--current`).
- Split by disjoint clause pools: a clause in v2 keeps its v2 split, other
  clauses go to dev or test by a seeded hash; each split's questions draw only
  from its pool. `split.py` is not rerun; v2 rows stay byte-identical.
- Gold: rows prefilled from the records as a proposal; `gold_total` computed by
  `eval/gold_total.py` (own code, not the step 2 tool) with the §17.3 rules;
  the maintainer checks every row against the official text in `review.md`
  (source text of the version valid at as_of shown beside each row), and
  `lint` checks every amount appears verbatim in that text.
- LLM only words the question (`draft-f-v1`, the draft deployment,
  temperature 0). 88 drafts; `build_dataset` keeps the first 40 accepted per
  split and fails with a clear message if fewer.
- Schema: `F` added to `GROUPS`; `gold_rows` and `gold_total` optional, written
  only when set; F requires both and a total equal to the recomputed one.
- Total fine accuracy and the F report slice are step 6; step 1 only keeps
  `run_eval`, `report` and `export_hf` working with F rows.

Tasks:

- [x] 1a. Test-author: acceptance tests (gold total rules, schema, v2 bytes,
  validate, lint, build, pools, offline drafting with a fake LLM, export).
  (commits: 31be728, 1f9331d)
- [x] 1b. Builder: `eval/draft_multi.py`, `eval/gold_total.py`, schema,
  build, lint, validate, export, report changes until 1a passes.
  (commits: 73605fe, b8bad9e, 81a623e; merged f9c1a2c, 915ea1a)
- [x] 1c. Review: Reviewer plus `ecc:code-reviewer`,
  `ecc:silent-failure-hunter`, `ecc:pr-test-analyzer`. Round 1: no high
  finding from the reviewers; accepted R1–R10 (one behavior per row in the
  prompt, points source text in review.md, strict review-edit parsing,
  suspension checks, no silent lint fallback, shuffled slots, even F count,
  gold_answer check) from the reviews plus an Azure trial run of 88 drafts.
  (commits: 14c0842, 5a50b95, 411dd1a; merged d0c9b3b). Round 2 re-review of
  the fix diff: no high or medium; one low kept as known (`_fresh_set` keeps
  a nested behavior set after 20 re-picks, silently; 0 cases on real data).
- [x] 1d. Lead: draft 88 candidates with Azure, `review.md` ready. Run at
  d0c9b3b, `--current 2026-12-23 --seed 0`, draft-f-v2, 88 drafts (44/44).
  v2 + drafts: `validate_dataset` 404 samples, 0 problems; `lint_dataset`
  0 F flags, 0 open.
- [x] 1e. Maintainer review of `eval/data/drafts-f/review.md` (HALT).
  Approved by the maintainer 2026-12-24 ("build v3 rồi commit đi").
  2026-12-23: Lead pre-review (own checker against consolidated versions plus
  reading every row), an independent re-review subagent and a decision
  subagent; written into review.md at the user's request: keep 40, fix 40,
  drop 8 (4 test, mutually inconsistent; 4 dev, F011/F020/F025/F026, so the
  first-40 cut keeps F041–F044). Defects: 3 missing suspensions (from
  `violations.jsonl`), articles of the wrong vehicle sub-type (Đ20/21/27…),
  vague thresholds. Trial build: 396 samples, F dev k=2/3/4 17/17/6, test
  24/10/6, validate 0 problems, lint 0 F flags. Waits for the maintainer's
  read-through.
  Outside reviews (user, 2026-12-23): F017/F021 suspensions confirmed against
  the Công báo files in `data/raw`; F008, F034, F051 reworded; F049 dropped
  (needs Đ22 K3 c, but Đ22 K3 is a dev clause). `build_dataset` gained
  `Sửa dòng N: provision=…`; `draft_multi --extra N --extra-split S` appends
  drafts after a reviewed run (k cycles 3, 4). 3 test extras drafted
  (F089–F091; F089 dropped, F090 fills test, F091 spare). Trial build: F dev
  17/17/6, test 23/11/6, validate 0 problems, lint 0 F flags.
  Third outside review: F070 dropped (no camera duty on 2020-03-10: NĐ
  10/2020 from 2020-04-01, NQ 66/NQ-CP paused fines to 2021-12-31), F091
  fills test (0 spare); F023/F041 used "xe được quyền ưu tiên" points on
  ordinary cars (F023 row dropped, F041 made an ambulance); F007 business
  age-limit row dropped; wording fixed in F039, F054, F056, F069, F084, F087.
  Corpus gap: 238/2026 Đ8 K3 (Đ21 K5 c from 2026-08-15) not applied
  ("unrecognized amendment command"); F080 gold unchanged. Trial build: F dev
  19/15/6, test 22/12/6; test car 31 / motorbike 9; validate 0, lint 0.
  3 more test spares (F092–F094): F093 dropped (exclusive trailer tiers,
  superheavy permit weight under Đ33 instead of Đ25), F092/F094 fixed; test
  42 kept, 2 spare. Validate 0, lint 0.
  2026-12-24, after 2ac4f76 (suspension links): drafted rows vs the new
  `violations.jsonl` (provision, vehicle, valid at as_of) differ in 3 rows,
  all suspensions the old extraction missed (F017 r4, F021 r2, F053 r1);
  review.md already fixes all 3, reviewed rows 0 mismatches. Trial build 396
  samples (keep 33, fix 49, drop 12), validate 0, lint 0 F flags, 0 open.
- [x] 1f. Build v3, validate, lint, commit; HF release waits for step 8.
  2026-12-24: `build_dataset --drafts eval/data/drafts-f --base v2
  --take-per-split 40` wrote `eval/data/luatgt-temporalqa-v3.jsonl`, 396
  samples (A106 B85 C40 D53 E32 F80); first 316 lines byte-identical to v2.
  F dev k=2/3/4 19/15/6, test 22/12/6; car/motorbike dev 25/15, test 31/9.
  `validate_dataset --current 2026-12-23 --counts …F=80` 0 problems;
  `lint_dataset` 0 F flags, 0 open; `scripts/check.sh` green (1136 passed).

## Risks And Recovery

- Step 0 below 95% → fix tools (most likely gaps in violation extraction)
  before step 4; if extraction gaps are large, park and ask whether to extend
  M5 extraction inside M9a.
- Agent does not beat `/api/ask` on group F → report the measured result;
  inspect traces before changing prompts; no test-set tuning.
- Router misroutes → tune the intent prompt on dev; fallback keeps answers
  available.
- Public `/mcp` abused → disable the route by config; the API keeps working.
- Recovery: all work on `feat/m9a-agent-mcp`; `/api/ask` behavior for
  non-routed intents is unchanged, so reverting the router restores v0.20
  behavior.

## Progress

- [x] Step 0: spec (§17), SPEC v0.21, plan, decision 0005.
- [x] Step 1: benchmark v3 group F (80 questions reviewed).
- [ ] Step 2: tool layer + step 0 sufficiency ≥ 95%.
- [ ] Step 3: MCP server + contract and security tests.
- [ ] Step 4: agent loop + fault-injection suite.
- [ ] Step 5: router, `/api/agent`, SSE events.
- [ ] Step 6: eval runs and results.
- [ ] Step 7: SPA agent view + e2e.
- [ ] Step 8: deploy, HF v3, README, PR.

## Decisions

User decisions from the spec interview, 2026-12-17:

- 2026-12-17: Spec M9 in detail; M10 and Serving Lab as goals and metrics only.
- 2026-12-17: Split M9 into M9a (multi-violation, comparison) and M9b
  (multi-turn, clarifying questions); the agent takes `messages` from M9a.
- 2026-12-17: Router inside `/api/ask` via query-understanding intents, plus
  `/api/agent`.
- 2026-12-17: JEV not used in M9a; optional ablation in M9b.
- 2026-12-17: Six tools (§17.3), mandatory verify after `finish`, MCP adds
  `verify_answer`, one envelope, step 0 gate ≥ 95%; no `compare_periods`.
- 2026-12-17: Benchmark v3 group F: 80 questions, machine-drafted,
  maintainer-checked against official text, dev 40 / test 40, published.
- 2026-12-17: Three model configurations compared; choice by the
  non-inferiority rule of §11.4 (margin −5 points).
- 2026-12-17: Budget 8 steps / 30k tokens / 45 s; fallback to the fast path;
  agent p95 ≤ 30 s; fallback rate ≤ 5%.
- 2026-12-17: MCP public at `/mcp`, no auth, read-only, with the §17.5
  protections; deploy needs a separate OK.
- 2026-12-17: Done criteria of §17.7.
- 2026-12-17: Min–max range only; "usual fine" to backlog (§15 Q5).
- 2026-12-17: SPA agent view of §17.6.
- 2026-12-17: Own state-machine loop, ADR vs LangGraph (decision 0005).
- 2026-12-17: Step order 0–8 above.
- 2026-12-17: M10 gated on rerank ≥ 30% of p95; Serving Lab on Qwen3-8B
  (§13 rows M10, SL).
- 2026-12-17: Harness branch merged first (PR #37 into #36, #36 squash-merged
  into `main` as 1282351); this branch rebased onto it.
- 2026-12-23: Total points for several violations follow the corpus, chosen
  by the agent at the user's request ("chọn phương án tối ưu"): fine sums;
  points of the highest-point violation (Decree 168/2024 Art. 50(1)(b)); none
  when a violation suspends the licence (Art. 5(2)); null before 2025. SPEC
  v0.22 (§17.3, §11.6, US-10 AC1).
- 2026-12-23 (auto): group F dev/test from disjoint clause pools instead of
  `split.py` — meets 40/40 exactly and keeps v2 frozen; families chained by
  2–4 clauses per question would make 40/40 unreachable with `split.py`.
- 2026-12-23 (auto): 88 drafts for 80 rows — room for rejected drafts, as v1
  drafted 20% spare (`draft.py:43`).
- 2026-12-23 (auto): Gate 1 taken as given by the user's "lên plan rồi làm
  giúp tôi đi, chỉ dừng lại khi cần tôi"; the maintainer review (1e) is the
  stop.
- 2026-12-23 (auto): vehicles allocated per (split, period) in proportion to
  usable clause counts, at most 5 drafts per clause per split, instead of
  half and half — the test motorbike pools of 168/2024 hold 4 clauses, all
  pinned by v2, so half and half reused one clause 11 times (now max 4);
  cost: test split is 9 motorbike / 35 car.
- 2026-12-23 (auto): review findings dismissed — null points from 2025
  counted as 0 (most violations deduct none; the review now shows the points
  source text); lost LLM calls on failure (client retries, a run costs
  cents and ~2.5 min).

## Needs your input

None open.

## Validation

- Focused proof: tool unit tests; step 0 sufficiency report; fault-injection
  suite; MCP contract and security tests.
- Integration or end-to-end proof: eval reports under `eval/reports/` for the
  §11.6 comparisons; Playwright e2e for the agent view; a recorded MCP client
  session.
- Repository-required checks: `bash scripts/check.sh`.

## Result

Complete after implementation.
