# Execution Plan: M9a Agent + MCP

Date: 2026-12-17

## Status

Completed 2026-12-27 (PR #38, squash commit 0fb5fe9, tag `m9a`).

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

### Step 2 detail: tool layer and step 0 (planned 2026-12-24)

Authority: SPEC §17.3 (tools, envelope, total rules, step 0 ≥ 95%), §17.5
(the MCP server reuses these tools: bounded arguments, no session state).

Code facts (read 2026-12-24): `question_period`/`has_date`/`overlaps`
(`retrieval/temporal.py:70-90`); `Pipeline._candidates`, `_lookup`,
`period` (`generation/generate.py:120-180`) hold hybrid, record lookup and
period logic inline; `PgStore.history` returns every version of one
provision (`db/store.py:143`); `PgStore.violations` filters by substring only
(`store.py:161`); `verify` (`generation/verify.py:85`); `eval/gold_total.py`
is the gold's own total code and must stay separate from the tool; group F
dev 40, group C dev 27 in `luatgt-temporalqa-v3.jsonl`; corpus has
`consolidated/88-2025-QH15.json` and `15-2012-QH13.json`.

Design:

- Package `src/luatgt/agent/`: `envelope.py` (Pydantic `Envelope`,
  `Provenance`), `tools.py` (six tools, each a Pydantic args model plus a
  function returning an `Envelope`), `__init__.py`. No LLM call in any tool.
- Backend: tools take a `ToolContext` with the loaded records, the retrieval
  parts of `Pipeline`, `earliest`, and a `history(provision_id)` callable.
  Served: `PgStore.history`; offline (tests, step 0): versions read from
  `data/processed/consolidated/*.json`. Same tool code on both.
- Stateless `result_id`: it encodes what it points to
  (`viol:<provision_id>@<valid_from>:<vehicle>`), so `compute_total_fine`
  resolves ids without a session store and the HTTP MCP server (step 3) needs
  no state. An id that does not resolve → `not_found`, never a guess.
- `search_provisions`: extract the ranking in `Pipeline.answer` into one
  method that both the fast path and the tool call; fast-path output must not
  change (existing tests and a cached v2 dev run, byte-equal ranked ids).
- `lookup_violation`: takes 1–4 behavior texts in one call (SPEC v0.23: a
  4-violation question fits the 8-step budget with room for retries); per
  text, hybrid (BM25 + dense) over `behavior_text`, filtered by as_of and
  vehicle (a record with no vehicle passes), then rerank; returns up to
  `limit` candidates with scores. `not_found` only when the filter leaves
  nothing; a low score is returned as a low score, not hidden.
- Output for the model: each candidate carries a readable citation ("điểm a
  khoản 5 Điều 6 Nghị định 168/2024/NĐ-CP") beside its id;
  `response_format: concise` (default) cuts the "trừ các hành vi …" exception
  lists of residual rows, `detailed` keeps the full text. Errors carry a
  `hint` that says what to change (allowed values, bounds).
- `compute_total_fine`: own implementation of the §17.3 rules (sums; points
  max from 2025-01-01, 0 when any row suspends, null before); does not import
  `eval/gold_total.py`. Rejects ids from different as_of periods.
- `finish`: args model only here (type, text, rows, citations); the number
  guard and verify run in the step 4 loop.
- Bounds for MCP reuse: `limit ≤ 20`, query and behavior text ≤ 500 chars,
  ≤ 10 ids per total.

Interface (contract for 2b; tests target only this):

- `luatgt.agent.envelope`: `Provenance(document_id, provision_id, citation,
  valid_from, valid_to | None, source_url | None)`; `Envelope(result_id |
  None, status: "ok" | "not_found" | "error", data, provenance:
  list[Provenance], hint | None)`, Pydantic models.
- `luatgt.agent.tools.ToolContext` (frozen dataclass): `records:
  Sequence[Violation]`, `history: Callable[[str], list[dict] | None]` (the
  `PgStore.history` shape), `earliest: date`, `current: date`, `match:
  Callable[[str, Sequence[Violation], int], list[tuple[Violation, float]]]`
  (ranks pre-filtered records for one behavior text), `search: Callable[[str,
  Period, str | None, int], list[tuple[Chunk, float]]]`, `source_urls:
  Mapping[str, str]` (document id → URL, default empty).
- `call(ctx, name, args: dict | str) -> Envelope`: validates with the tool's
  args model; unknown tool or invalid args → `status="error"` with a `hint`
  naming the field and the allowed values or bound; never raises for bad
  input. `TOOLS` maps name → (args model, function); `openai_tools()` returns
  the six tools in the OpenAI `{"type": "function", "function": {name,
  description, parameters}}` shape, parameters from `model_json_schema()`.
- Args (Pydantic, extra fields forbidden):
  - `resolve_date(question ≤ 2000)` → data `{from, to, source: "question" |
    "default_today", in_corpus_range}`; `in_corpus_range` false when the
    period ends before `earliest` or starts after `current`.
  - `search_provisions(query ≤ 500, as_of? | date_from? + date_to?,
    vehicle_type?, limit 1–20 = 5)`: exactly one date form; → data
    `{results: [{chunk_id, provision_ids, citation, text, valid_from,
    valid_to, score}]}`; empty → `not_found`.
  - `lookup_violation(behaviors: 1–4 texts ≤ 500, vehicle_type?, as_of, limit
    1–20 = 5, response_format: "concise" | "detailed" = "concise")`: records
    valid at as_of (`valid_from ≤ as_of < valid_to`) and, when a vehicle is
    given, of that vehicle or none, ranked by `ctx.match` per behavior → data
    `{results: [{behavior, status, candidates: [{result_id, provision_id,
    citation, behavior_text, vehicle_type, fine_min, fine_max, points,
    suspension_min_months, suspension_max_months, other_penalties,
    valid_from, valid_to, score}]}]}`; envelope `not_found` only when every
    behavior has no candidate. `concise` cuts `behavior_text` at its "trừ các
    hành vi" exception list.
  - `result_id` of a candidate: `viol:<provision_id>@<valid_from>:<vehicle |
    any>`; resolved against `ctx.records` with no other state.
  - `get_provision(ref ≤ 200: provision id or citation text, as_of)` → data
    `{provision_id, citation, as_of, text | None, timeline: [{valid_from,
    valid_to, amended_by}]}`; unknown provision → `not_found`; known but no
    version at as_of → `not_found` with the timeline in data.
  - `compute_total_fine(result_ids: 1–10, as_of)`: an id that does not
    resolve → `not_found` (hint lists it); a duplicate id, or a record not
    valid at as_of → `error`; → data `{fine_min, fine_max, points, rows,
    suspensions, other_penalties}` with sums of fines; points null before
    2025-01-01, 0 when any row has suspension months > 0, else the max of
    row points (null as 0).
  - `finish(type: "answer" | "refusal", text ≤ 4000, rows: result ids,
    citations: provision ids)` → `ok` with the args as data.
- `citation` text comes from `generation.prompts.cite`.

Step 0 (tool sufficiency, SPEC §17.3):

- Questions: every dev question of group F (40, about 105 behaviors) and
  group C (27), one scripted tool sequence each in
  `eval/data/step0/sequences.jsonl`; negatives: the false-premise questions
  of group E dev.
- Script rule: tool arguments use only what the question says (behavior
  phrases copied or shortened from the question, its date, its vehicle); never
  the gold `behavior_text` or a gold provision id. A second run passes the
  whole question as the behavior text, as a floor for argument sensitivity.
- Measure A, sufficiency (the gate): oracle pick, the candidate whose
  provision is the gold one when it is among the `limit` returned. F correct
  when the total (min, max, points) equals `gold_total`; C correct when every
  period's min–max built from tool output equals the gold answer's. Gate
  ≥ 95% of the 67 questions (≥ 64).
- Measure B, ranking (diagnostic): per behavior, the gold record's rank:
  Hit@1, Recall@5, MRR, for the scripted and the whole-question arguments;
  top-1 score of negatives vs positives, to pick a low-score threshold for
  step 4 from data instead of a guess.
- Failure classes for every miss: gold not in candidates, in candidates
  below rank 5, wrong record data (extraction), wrong total.
- `eval/step0.py` runs offline (no Azure call), writes
  `eval/reports/step0-<timestamp>.json` with each miss's tool outputs, and
  exits non-zero below the gate, so a rerun is a regression check.
- Below the gate: fix the tools (likely lookup ranking or extraction gaps),
  rerun; extraction gaps too large for M9a → PARK (Risks above).

Tasks:

- [x] 2a. Legal check: read Law 88/2025 and Law 15/2012 (as amended) in the
  corpus for the multiple-violation and points rules; record the articles
  here. A conflict with §17.3 → PARK with a SPEC change proposal.
  2026-12-24, from `data/processed/consolidated/*.json`: no conflict.
  Fines per violation, summed: Law 15/2012 Art. 3(1)(d) ("bị xử phạt về
  từng hành vi vi phạm"), version 2013-07-01, and as amended by 67/2020 from
  2022-01-01 (adds the repeat-offence exception, out of scope), still valid;
  Law 88/2025 amends Arts. 37a, 38–, 54, 87, not Art. 3. Decree 168/2024
  Art. 5(2) (fine each violation; suspension replaces points) and Art.
  50(1)(b) (only the highest-point violation), both from 2025-01-01, not
  amended by 238/2026. Decree 100/2019 Art. 81(2) carries the summing rule
  only from 2022-01-01 (its 2020 text is about suspension length); for
  2020–2021 the basis is Law 15/2012 Art. 3(1)(d), same result. Decree
  46/2016 periods: same Law article.
- [x] 2b. Tests first: envelope shape, each tool's ok/not_found/error,
  bounds, `result_id` round trip, total rules (own fixtures, not
  `gold_total`), fast-path ranking unchanged. Test-author (Sonnet, own
  worktree, contract only): 49 tests (0fd4b5b, merged). Two test fixes with
  evidence: vehicle `motorcycle` → `motorbike` (data: 280 motorbike rows, 0
  motorcycle; the contract named no values), and the token-overlap fake
  checks the best candidate only.
- [x] 2c. Build `src/luatgt/agent/` (envelope, tools, backends) and
  `Pipeline.rank` until 2b passes; `scripts/check.sh` green (37e79e4).
- [x] 2d. Step 0 (20bfdea, rerun after review 1fde5a8). Behavior arguments
  in `eval/data/step0/args.jsonl`, written by a subagent that saw only the
  questions (no gold, no records). Report
  `eval/reports/step0-20261223T184155Z.json`, int8 ONNX, no Azure call:
  - A (gate): 66/67 = 98.5% ≥ 95%, PASS; C 27/27, F 39/40. Miss: F004
    "không lắp thiết bị ghi hình người lái" (ô tô đầu kéo), gold
    Đ21 K3 b at rank 6 (camera rows of several vehicle Articles).
  - B, scripted arguments: F (107 behaviors) Hit@1 0.841, Recall@5 0.991,
    Recall@20 1.0, MRR 0.914; C (60 lookups) Hit@1 0.75, Recall@5 1.0.
    Colloquial subset: F 21/21, Recall@5 1.0; legal F 18/19.
  - B, whole question as the behavior (floor): F Hit@1 0.103, Recall@5
    0.374, Recall@20 0.813; C Hit@1 0.556, Recall@5 0.926. Splitting a
    multi-violation question into behaviors is what makes lookup work; the
    loop's prompt must ask for it.
  - Negatives (group E dev, 12 behaviors with a lookup; 9 off-domain
    questions have none): top-1 rerank score min 0.05, median 0.17, max
    0.61; hits' top-1 (n 135) min 0.43, median 0.99. Overlap 0.43–0.61, n
    12: no threshold chosen here.
  - Limits: a ceiling, not agent quality (oracle pick among 5, best rank
    over behaviors); questions were LLM-drafted from the records, so their
    words are close to `behavior_text` (the colloquial subset holds up);
    dev only.
- [x] 2e. Review: Reviewer (Sonnet), `ecc:rag-pipeline-reviewer`,
  `ecc:code-reviewer`, fresh contexts, same vendor (not cross-vendor
  checked). No high. Fixed (1fde5a8, regression tests in
  `tests/test_agent_review_fixes.py`): `call` raised on non-object args and
  backend failures; unbounded id strings; silent empty history on a missing
  folder; matcher keyed by object identity; `Pipeline.rank` short of
  `limit` under a small rerank pool; rows with no fine added as 0 silently
  (now `no_fine`); step 0 C walk jumped to gold version starts (now corpus
  boundaries; C still 27/27); missing-args check for the gate; C failure
  class. Dismissed: "arguments written with the gold in view" (the writer
  saw questions only); rerank cache mixing int8/fp32 (keyed by model name,
  `rerank.py` `_key(self.inner.name, ...)`). Kept as known, for step 4/6:
  low-score threshold from 12 negatives; fused-pool sweep (20/50/100) on
  free text; duplicate rate in top 5; lax date parsing (`as_of: 0` →
  1970-01-01, answers not_found).
- [x] 2f. Commits: 4c89d48, 1b8b005, 0fd4b5b, 37e79e4, 20bfdea, 1fde5a8.

### Step 3 detail: MCP server (planned 2026-12-24)

Authority: SPEC §17.5 (transports, tools, `outputSchema`, `instructions`,
protections), US-11 AC1–AC3 (contract tests, security tests, recorded demo),
§17.3 (tools and envelope from step 2). Risk tier high (public endpoint,
untrusted input): adds `cap:security-review`.

Facts (read 2026-12-24):

- SDK: `mcp` 2.4.1 on PyPI (not yet a dependency). Protocol 2026-07-28
  requests are sessionless by construction; `stateless_http=True` makes the
  legacy leg sessionless too. A mounted `streamable_http_app()` needs the host
  app's lifespan to enter `session_manager.run()`, or every request fails.
- SDK transport security: invalid `Origin` → 403, missing `Origin` → allowed
  (exactly §17.5); it also checks `Host` against `allowed_hosts` (421), so the
  Azure hostname must be configured.
- Low-level `Server`: we give `input_schema`/`output_schema` and build
  `CallToolResult(content, structured_content, is_error)`; an exception is a
  protocol error, a tool error the model can read is `is_error=True`.
  In-memory `Client(server)` serves contract tests without a transport.
- Code: `agent.tools.TOOLS` holds five public tools plus `finish`;
  `verify_answer` does not exist yet. `generation.verify.verify(answer,
  context, corpus_ids, records)` checks citations and amounts against
  passages. API: `RateLimiter` and `throttle` (`api/main.py:358,469`), the ask
  semaphore `slots` is local to `create_app` (`main.py:467`); one Postgres pool
  shared by dense search and `PgStore`. `eval/step0.py:291` `build_context`
  builds an offline `ToolContext`.

Design:

- Package `src/luatgt/mcp/`: `server.py` (low-level `Server`, built from
  `TOOLS` minus `finish` plus `verify_answer`; `instructions` per §17.5),
  `http.py` (mount at `/mcp` in `create_app`, transport security, rate limit
  middleware), `__main__.py` (stdio: `uv run python -m luatgt.mcp`).
- One schema source: `input_schema` = the args model's `model_json_schema()`;
  `output_schema` = `Envelope.model_json_schema()`. Calls go through
  `agent.tools.call()`, so bounds, extra-field rejection and hints stay the
  same as the agent's. `status="error"` → `is_error=True`; `ok` and
  `not_found` → normal results (a miss is data, not a failure).
- `content` carries the envelope as JSON text too, for clients that read
  only text.
- `verify_answer(answer ≤ 4000, result_ids ≤ 10, provision_ids ≤ 20, as_of)`:
  stateless like `result_id`: rebuilds the context from the given ids
  (records and provision text at as_of), runs `verify`, returns `{ok,
  problems, checked_citations, checked_amounts}`. Ids that do not resolve are
  listed as problems, never guessed. (Q1 below.)
- `ToolContext` builder moves from `eval/step0.py` to
  `agent/backends.py` (`offline_context`, `served_context(pipeline, store)`);
  step 0 and stdio use offline, `/mcp` uses served.
- Read-only role: `/mcp` tools read through a second pool from
  `LUATGT_MCP_DATABASE_URL` (a role with SELECT only, plus
  `default_transaction_read_only = on` on connect); dense search on that pool
  shares the loaded embedder. Unset → `/mcp` is not mounted (the API keeps
  working). The role's SQL goes in `src/luatgt/db/schema.py`; creating it on
  Azure is step 8.
- Rate limit: own `RateLimiter(30, …)` per IP on `/mcp` (each POST counts),
  429 with `Retry-After`, client IP via the existing `_client_ip`.
- Busy: the ask semaphore moves to `app.state`; `search_provisions`,
  `lookup_violation` and `verify_answer` take a slot without blocking.
  (Q2 below on how "busy" reaches the client.)
- Config: `LUATGT_MCP_ALLOWED_HOSTS` (Host allowlist), allowed origins =
  `LUATGT_CORS_ORIGINS`.
- Dependency: `uv add mcp` (main group).

Answers (2026-12-24, user: "verify_answer nhận id, bận thì trả isError"):
Q1 A, Q2 A; SPEC v0.24 (§17.5).

Interface (contract for 3b; tests target only this):

- `luatgt.agent.tools`:
  - `VerifyAnswerArgs(answer: 1–4000 chars, result_ids: ≤ 10 ids = [],
    provision_ids: ≤ 20 ids = [], as_of: date)`, extra fields forbidden.
  - `verify_answer(ctx, args) -> Envelope`: builds the context from the ids
    only (a resolved `result_id` gives its record, valid at as_of; a resolved
    provision id gives the text of its version valid at as_of from
    `ctx.history`); runs `generation.verify.verify`; a citation exists when
    it is in `ctx.corpus_ids` or `ctx.history(id)` is not None. Envelope
    `status="ok"` with data `{ok: bool, problems: list[str], citations:
    list[str], unresolved: list[str]}`; an id that does not resolve (unknown,
    or no record/version at as_of) is in `unresolved`, named in a problem,
    and makes `ok` false. Provenance: the resolved records and provisions.
  - `ToolContext.corpus_ids: Collection[str]` (default empty).
  - `PUBLIC_TOOLS`: the MCP registry, name → (args model, function):
    `resolve_date`, `search_provisions`, `lookup_violation`,
    `get_provision`, `compute_total_fine`, `verify_answer` (no `finish`).
    `TOOLS` (the agent's six) is unchanged.
  - `call(ctx, name, args, tools=TOOLS)`: the registry is a parameter.
- `luatgt.mcp.server`:
  - `INSTRUCTIONS: str`: cite only tool results; call `verify_answer`
    before answering.
  - `build_server(context: ToolContext | Callable[[], ToolContext], slots:
    threading.Semaphore | None = None) -> mcp.server.Server` (low-level).
    `tools/list`: the six `PUBLIC_TOOLS`, `input_schema` = the args model's
    `model_json_schema()`, `output_schema` = `Envelope.model_json_schema()`,
    description = the function docstring. `tools/call`: through `call(...,
    PUBLIC_TOOLS)`; `structured_content` = `envelope.model_dump(mode="json")`,
    `content` = one text block with the same JSON, `is_error` = status is
    `"error"`. `search_provisions` and `lookup_violation` take a slot with
    `acquire(blocking=False)` and release it after; none free → `is_error`,
    an error envelope whose hint says "busy" and "retry". Unknown tool
    (`finish` included) → `is_error` with a hint listing the tools.
- `luatgt.api.main`:
  - `create_app(..., mcp_context: ToolContext | Callable[[], ToolContext] |
    None = None)`; `/mcp` is mounted when `mcp_context` is given or
    `LUATGT_MCP_DATABASE_URL` is set; otherwise `/mcp` is 404 and nothing
    else changes.
  - `Settings.mcp_rate_per_minute = 30` (`LUATGT_MCP_RATE_PER_MINUTE`),
    `Settings.mcp_allowed_hosts: tuple[str, ...] = ()`
    (`LUATGT_MCP_ALLOWED_HOSTS`, comma list; empty → localhost only:
    `127.0.0.1:*`, `localhost:*`, `[::1]:*`). Allowed origins =
    `cors_origins`.
  - `/mcp` (Streamable HTTP, JSON responses, no session needed): `Host` not
    allowed → 421; `Origin` present and not allowed → 403; no `Origin` →
    served. Each request to `/mcp` counts against a per-IP limit of
    `mcp_rate_per_minute` per sliding minute → 429 with `Retry-After`;
    separate from the `/api/ask` limits (neither spends the other's quota).
  - `app.state.slots`: the semaphore `/api/ask` uses (size
    `max_concurrent_asks`), shared with `/mcp`.
- `luatgt.mcp.stdio.serve(ctx: ToolContext) -> None`: serves
  `build_server(ctx)` over stdin/stdout until EOF; `python -m luatgt.mcp`
  calls it with the offline context.
- `luatgt.db.store.open_reader(url: str) -> ConnectionPool`: every
  connection refuses writes (`default_transaction_read_only`).

Tests (written first, `tests/test_mcp_*.py`):

- Contract (in-memory `Client`): `list_tools` = exactly the six names, each
  with input and output schema, `finish` absent; every tool's ok / not_found /
  error shape; `structured_content` validates against `output_schema`;
  invalid args → `is_error` with the hint; provenance present (US-11 AC2).
- HTTP (ASGI client): `/mcp` reachable inside `create_app`; bad `Origin` →
  403, no `Origin` → 200, foreign `Host` → 421; 31st request in a minute →
  429; busy slot → Q2's behavior; `/api/ask` unchanged.
- Security: oversize args, deep JSON, unknown tool, extra fields; the reader
  pool refuses a write (Postgres test, skipped without
  `LUATGT_TEST_DATABASE_URL`).
- stdio: one subprocess round trip (`initialize`, `tools/list`, one call).

Tasks:

- [x] 3a. Q1 A, Q2 A (user, 2026-12-24); SPEC v0.24 §17.5.
- [x] 3b. Tests first (team mode, Test-author Sonnet in its own worktree,
  0f0ddfe, a875f00): 98 tests, red before the code. Two test defects fixed by
  the author on the Lead's evidence: deep JSON failed inside the SDK client
  before reaching the server (now through `call`); a problem-text check
  assumed "5.000.000" while `verify` writes "5,000,000".
- [x] 3c. Built (4b540f8, fecd4e6, 861f335): `verify_answer` +
  `PUBLIC_TOOLS`, `open_reader` + `READER_ROLE_SQL`, `luatgt.mcp`
  (server, http, stdio, `__main__`), `/mcp` in `create_app`.
- [x] 3d. Demo (2963e0a): `scripts/mcp_demo.py` (SDK client over stdio:
  list, lookup 2 behaviors, total, verify twice), transcript in
  `docs/mcp-demo.md` with a Claude Desktop config snippet (US-11 "recorded
  demo"). Session 29 s with warm caches; the first stdio start encoded the
  int8 chunk vectors once (1,261 s on this CPU), no stdout noise during load.
  The demo found two issues the fake-context tests could not: verify_answer
  rejected the total compute_total_fine returns (fixed 956730a, tests
  8022b68); "vượt đèn đỏ" ranks "Gây mất trật tự trên xe" first (Điều 33)
  while the decree wording finds 168/2024 Đ7.K7.c — slang-to-legal ranking
  is step 4/6 work (step 0 measure B), the demo uses decree wording.
- [x] 3e. Review: Reviewer (Sonnet) and `ecc:security-reviewer`, fresh
  contexts, same vendor (not cross-vendor checked). Fixed (8b7c867,
  regression tests 33abd7f, `tests/test_mcp_review_fixes.py`): tools ran on
  the event loop (a search stalled the whole API) → worker thread; served
  context built inside startup (≈ 865 s to encode 2,303 records without the
  cache, measured by the Reviewer) → background load, "warming up" error
  until ready; `open_reader` did not fail fast → `wait(timeout)`, pool
  `timeout`; `verify_answer` unbounded history queries → 30 per call; record
  source provisions flagged "not in context"; reader role had SELECT on
  `feedback` (user comments) → corpus tables only; lifespan leaked the
  pipeline pool on a failed startup; no warning on an empty Host allowlist;
  stdio history from JSON while search used Postgres. Dismissed: "Azure
  embedding cost on /mcp" (the embedder is local ONNX, `build_pipeline`).
  Kept for step 8: ship the record-vector cache in the image (or the
  warm-up takes minutes); confirm the Azure ingress appends the client IP
  (`LUATGT_TRUSTED_PROXY`); CORS for browser MCP clients is off on purpose
  (Origin allowlist = the SPA); rate-limiter dicts pruned daily only
  (as before); `verify.sentences` is quadratic on many line breaks (fast
  path code, 0.53 s at 4,000 chars).
- [x] 3f. Commits above; check.sh: 1317 passed, 14 skipped, ruff and mypy
  clean.

### Step 4 detail: agent loop (planned 2026-12-24)

Authority: SPEC §17.4 (own loop, tool calling in `ChatModel`, budgets,
retries, fallback, spans, model configurations), §17.3 (numbers must
reference a `result_id`; verify after `finish` is mandatory; unspecified
vehicle lists every type), §17.1 (input is `messages`), §17.7 (fault-injection
100%, fallback ≤ 5%, p95 ≤ 30 s), decision 0005. Size large; risk tier high
(fines and points reach users).

Facts (read 2026-12-24):

- `ChatModel` (`llm/__init__.py:20`): `chat(messages: list[dict[str, str]])
  -> str` only. `AzureChat`: timeout 60 s, `max_retries=1`, counts usage.
  `CachedChat` keys on (model, messages); `FakeChat` replies by callback.
- OpenAI SDK (Context7, openai-python): `chat.completions.create(tools=...,
  tool_choice=...)`; the reply's `message.tool_calls` hold id, function name
  and arguments as a JSON string; each result goes back as `{"role": "tool",
  "tool_call_id", "content"}` after the assistant message that made the
  calls; `with_options(timeout=..., max_retries=...)` per request; SDK
  default is 2 retries.
- Tools: `agent.tools.call()` never raises and returns an `Envelope`;
  `openai_tools()` gives the six tools (with `finish`) in the OpenAI shape;
  `FinishArgs(type, text ≤ 4000, rows ≤ 10 result ids, citations ≤ 20
  provision ids)`; `verify_answer` rebuilds a context at one `as_of` and
  accepts the computed total for ≥ 2 rows.
- `verify(answer, context, corpus_ids, records)` (`generation/verify.py:85`):
  each citation exists and is in context; each amount is backed by a source
  its own sentence cites.
- Fast path: `Pipeline.answer(question, current, as_of)` → `Generated`.
- Tracing: `api/tracing.py` writes one Langfuse observation per ask; the v4
  SDK (Context7) nests children with `parent.start_observation(name,
  as_type="span" | "generation" | "tool")`.
- Step 0 ranking: scripted arguments F Hit@1 0.841, Recall@5 0.991; whole
  question as the behavior F Hit@1 0.103. The model has to split behaviors
  and reword slang (the step 3 demo: "vượt đèn đỏ" ranks Đ33 first). No
  low-score threshold was chosen (12 negatives).

Survey of comparable loops (2026-12-24, docs read by a fetch agent; adopted
items are marked in Design with "(survey)"):

- Pydantic AI `UsageLimits`: the request limit is checked before each step,
  `tool_calls_limit` before a batch runs (a batch that would cross it runs
  none), token limits after each response; output validators raise
  `ModelRetry`, default output retries 1; `FunctionModel` scripts tool calls
  from the messages for tests.
- LangGraph prebuilt agent: when `remaining_steps < 2` and the model still
  asks for tools, it ends with a "need more steps" message instead of
  raising; `ToolNode(handle_tool_errors)` turns tool exceptions into tool
  results.
- OpenAI Agents SDK: `max_turns` counts model invocations; overrun raises
  `MaxTurnsExceeded` and loses partial results (forum reports).
- smolagents: `max_steps` (default 20), `final_answer_checks` run before a
  final answer is accepted, typed step records, step callbacks.
- OpenHands stuck detector: 4 identical action–observation pairs or 3
  identical failing actions count as stuck.
- mini-swe-agent: a linear, append-only message history ~100 lines; in
  published runs the step limit is hit often, the cost limit almost never.
- OpenAI function calling: `strict: true` makes arguments follow the schema
  (every property required, optional ones as `null` unions,
  `additionalProperties: false`); `parallel_tool_calls: false` allows at
  most one call; `tool_choice` can force one function; fewer than 20 tools.
- Prompt caching (OpenAI, Azure): automatic from 1,024 prefix tokens, hits
  in 128-token steps; the prefix includes tool definitions and history, so
  keep system prompt and tools byte-stable and put dynamic text last;
  `cached_tokens` is reported in usage.
- Anthropic (writing tools, context engineering, building effective
  agents): return only high-signal fields; actionable errors; the smallest
  context that works; clear raw tool results once used; make predictable
  steps a workflow and keep the agent for the open part; always a stopping
  condition.
- Vietnamese traffic-law agents (meowwkhoa, kelvin2250, LAURA, a SciTePress
  router + MCP chatbot): none publishes a budget, number guard or
  fault-injection suite; nothing to copy beyond the step 0 survey.

Design:

- `llm`: a new `ToolChatModel` Protocol, `chat_tools(messages, tools, *,
  tool_choice="auto", timeout) -> ToolReply(content | None, tool_calls:
  tuple[ToolCall(id, name, arguments: str), ...], prompt_tokens,
  completion_tokens, cached_tokens)`. `AzureChat` implements it
  (temperature 0, `with_options(timeout=..., max_retries=0)`); `FakeToolChat`
  replays a script whose items are replies, exceptions, or functions of the
  messages (survey: `FunctionModel`, so a reply can use the ids a fake tool
  returned). `ChatModel` stays as is, so the fast path does not change. Loop
  messages are `list[dict[str, Any]]`, append-only (survey: cache prefix).
- Strict schemas (survey): `agent_tools()` gives the six tools with
  `strict: true`, built from the args models (optional fields as `null`
  unions, all required, no extra properties); the loop treats `null` as the
  default. Azure gpt-4.1 support is checked in 4f; a server without strict
  (vLLM) gets the plain schemas, and `call()` still validates.
- Prompt layout for the cache (survey): system prompt, then tools, both
  constant; today's date and the question go in the user message, never the
  system prompt.
- `agent/loop.py`: explicit states (an `Enum`, one function per state, so a
  LangGraph port maps state → node, 0005 follow-up):
  `PLAN` (LLM call) → `ACT` (run the reply's tool calls in order) → `PLAN` …;
  a `finish` call → `CHECK` (guard + verify) → `DONE`, or back to `PLAN`
  with the problems as the `finish` tool result; budget hit or LLM failure
  after retries → `FALLBACK`.
- Budget (§17.4): 8 tool steps = 8 tool calls, each `finish` attempt
  counted; several calls in one reply count one each. Checked before acting
  (survey: Pydantic AI): a batch that would cross 8 runs none. 30k tokens =
  prompt + completion summed over every LLM call, checked after each reply
  and before the next (last prompt size + new tool results, estimated at 3
  chars per token, must fit). 45 s wall clock from the start; each LLM call
  gets `timeout = min(30, remaining)`.
- Last call is `finish` (survey: LangGraph `remaining_steps`): when one
  step is left, or less than 10 s, the next LLM call has `tool_choice`
  forced to `finish`, so the model answers from what it has instead of the
  run ending empty; the guard still checks it. Aim: fewer fallbacks (§17.7
  ≤ 5%) with no unchecked number.
- Date in code first (survey: workflow for the predictable part): the loop
  runs `resolve_date` on the question before the first LLM call and adds it
  as an assistant tool call plus tool result, so the model starts with the
  date and saves one LLM round trip. Not counted as a step. A flag turns it
  off for the step 6 ablation.
- Repeated calls (survey: OpenHands): a call with the same name and
  canonical arguments as an earlier one in the run gets the earlier envelope
  back with a note "đã gọi y hệt", still counts as a step; the third
  identical call ends the run → `FALLBACK`, reason `stuck`.
- Results for the model (survey: high-signal fields): the loop keeps the
  full envelope in `Evidence` and sends the model a compact JSON (no nulls,
  no indentation, provenance cut to citation and dates). If 4f shows the
  token budget is tight, older `search_provisions` texts are replaced by
  their citations (survey: tool result clearing); the guard reads
  `Evidence`, not the messages, so clearing cannot weaken it.
- Retries: in the loop, not the SDK: rate limit, timeout, connection error
  and 5xx → backoff 1 s then 2 s (2 retries), never sleeping past the
  deadline; any other error → `FALLBACK` at once.
- A reply with no tool call: one nudge ("kết thúc bằng finish"), a second →
  `FALLBACK`; it counts as an LLM call, not a tool step.
- Guard and verify on `finish`, against the evidence this run saw:
  - each id in `rows` came from a `lookup_violation` result of this run; each
    id in `citations` came from a provenance or result of this run; otherwise
    rejected;
  - the `verify` context: the `rows` records, each at its own `valid_from`
    (a comparison spans periods), the cited provisions as citations only
    (their text backs no number: every number comes from a `result_id`,
    §17.3), and the computed total passage when the rows are one offender's
    violations: one period and one vehicle type (rows listed per vehicle are
    alternatives, never summed; review round 1);
  - `verify` must pass for `answer` and `refusal` alike;
  - 2 rejected finishes → `FALLBACK`. A partial total is never returned.
- Output built by code: `AgentResult(status: "answer" | "refusal" |
  "fallback", text, rows, total, citations, steps, usage, timings,
  fallback_reason, fallback)`. `rows` come from the records (fine, points,
  suspension, citation) and `total` from `compute_total_fine` when the rows
  share one period, else None. The step 7 table reads `rows` and `total`, so
  every number on screen comes from a record.
- Fallback: the injected fast path `(question, current, as_of) ->
  Generated`, question = the last user message; `fallback_reason` is one of
  `steps`, `tokens`, `time`, `llm_error`, `format`, `rejected`, `stuck`. The note text
  is UI (step 5/7).
- Hybrid (§17.4): with `writer` set, the driver's `finish` triggers one
  writer call on the same transcript with `tool_choice` forced to `finish`;
  the writer's `finish` is the one checked.
- Prompt (`agent/prompts.py`, Vietnamese, versioned id in the result): get
  the date first; one `lookup_violation` with every behavior split out in
  decree wording; reword and look up again when the top candidate's
  `behavior_text` does not match; unspecified vehicle → every vehicle type
  (US-01 AC2); totals only through `compute_total_fine`; cite the readable
  citation; refuse when out of range or nothing matches.
- Events: `on_event(Step)` per LLM call, tool call, check and fallback:
  `Step(index, kind: "llm" | "tool" | "check" | "fallback", name, args,
  status, started, ended, prompt_tokens, completion_tokens)`. One stream
  feeds tracing (here), SSE (step 5) and eval traces (step 6).
- Tracing: `Tracer.record_agent(trace_id, question, result)`: a root
  `agent` observation, one child per step (`generation` with usage for LLM
  calls, `tool` for tools, `span` otherwise); `NoopTracer` does nothing.
  The API wiring is step 5.

Interface (contract for 4b; tests target only this):

- `luatgt.llm`: `ToolCall(id, name, arguments: str)`, `ToolReply(content:
  str | None, tool_calls: tuple[ToolCall, ...], prompt_tokens: int,
  completion_tokens: int, cached_tokens: int = 0)`, `ToolChatModel` Protocol
  (`name`, `chat_tools(messages, tools, *, tool_choice: str | dict = "auto",
  timeout: float) -> ToolReply`), `AzureChat.chat_tools`,
  `FakeToolChat(script: Sequence[ToolReply | Exception | Callable[[list],
  ToolReply]], name="fake")` with `.calls` (each call's messages, tools,
  tool_choice, timeout); past its script → `AssertionError`.
- `luatgt.agent.tools`: `agent_tools(strict: bool = True)` (the six tools,
  strict-mode schemas); `openai_tools()` unchanged.
- `luatgt.agent.loop`: `Budget(steps=8, tokens=30_000, seconds=45.0,
  finish_margin_s=10.0)`; `Agent(ctx, driver, fallback, *, writer=None,
  budget=Budget(), prefill_date=True, strict=True, clock=time.monotonic,
  sleep=time.sleep)`; `Agent.run(messages, current, as_of=None,
  on_event=None) -> AgentResult`; `AgentResult` and `Step` fields as in
  Design, plus `AgentResult.messages` (the transcript, for eval and
  debugging); `State` enum.
- `luatgt.agent.guard`: `check_finish(ctx, args: FinishArgs, seen: Evidence)
  -> Check`; `Evidence` collects result ids, provision ids, records and
  provision text from the run's envelopes.
- `luatgt.api.tracing`: `Tracer.record_agent(*, trace_id, question, result)`.

Fault-injection suite (`tests/test_agent_faults.py`, §17.7: 100% pass), all
with `FakeToolChat` and a fake clock:

1. 429, then success → answer, one retry in `steps`.
2. Timeouts until the deadline → `fallback`, reason `llm_error`, by 45 s.
3. A 400 error → `fallback` at once, no retry.
4. Invalid JSON, unknown tool, extra field → error envelope to the model; it
   corrects → answer.
5. A tool backend raises → error envelope; the loop goes on.
6. Never calls `finish` → reason `steps`, the 9th call not run.
7. Usage over 30k → reason `tokens`.
8. A slow model (clock) → reason `time`.
9. An amount not backed by `rows` → rejected; a corrected finish → answer.
10. A row id never returned, an invented citation → rejected.
11. Two rejected finishes → reason `rejected`; no total in the result.
12. Text with no tool call → nudge, then answer; twice → reason `format`.
13. Several calls in one reply → all run in order, `tool_call_id`s match,
    each counts.
14. Rows from two periods → each checked at its own date, `total` None.
15. Hybrid → the writer's finish is used and checked.
16. `refusal` finish → status `refusal`; an amount in it is still checked.
17. The fallback itself raises → the exception propagates (the API answers
    500 as today), never a made-up answer.
18. Seven steps used → the 8th LLM call has `tool_choice` forced to
    `finish`; a good finish → answer, a bad one → reason `rejected`.
19. Less than 10 s left → forced `finish` the same way.
20. A batch of 3 calls with 2 steps left → none run → forced `finish`.
21. The same call twice → the second gets the first envelope and the note;
    a third → reason `stuck`.
22. `prefill_date` → the first LLM call already holds a `resolve_date`
    call and result; off → it does not.
23. Next prompt estimated over the token budget → reason `tokens` before
    the call is sent.
24. Strict schemas: every tool schema has all properties required and
    `additionalProperties: false`; a `null` optional becomes its default.

Out of scope here: router, `/api/agent`, SSE (step 5); model choice and eval
(step 6); UI (step 7); `CachedChat` for tool replies (step 6, when dev reruns
need it); a vLLM `ChatModel` (Serving Lab).

Tasks:

- [x] 4a. This section: design, interface, fault list.
- [x] 4b. Tests first: fault suite, guard, `AzureChat.chat_tools` with a
  patched `openai.AzureOpenAI`, `record_agent` with a fake Langfuse module.
- [x] 4c. `llm`: `ToolChatModel`, `AzureChat.chat_tools`, `FakeToolChat`.
- [x] 4d. `agent/guard.py`, `agent/prompts.py`, `agent/loop.py`.
- [x] 4e. `Tracer.record_agent`.
- [x] 4f. Azure smoke run: 10 dev questions (6 F, 4 C), gpt-4.1-mini
  driver; steps, tokens, latency and fallbacks to
  `eval/reports/agent-smoke-<timestamp>.json`. Dev only, no result claim.
  It checks that 30k tokens and 45 s fit; if they do not, park a question
  (a SPEC change), never change the budget silently. Also records
  `cached_tokens` per call (does the cache hit from call 2?) and whether
  Azure accepts `strict: true` on this API version.
- [x] 4g. Review: Reviewer and `ecc:silent-failure-hunter`, fresh contexts.
- [x] 4h. Commits; check.sh.

Step 4 results (2026-12-24, team mode: Lead Opus builds, Test-author and
Reviewer Sonnet, same vendor, not cross-vendor checked):

- 4b: Test-author wrote 81 tests first (6836006), one test defect fixed on
  the Lead's evidence (0beb60e: fault 13 picked the prefilled call); 90/90
  pass on the first build (7e4c008). tt_guard ok on every Test-author run.
- 4g: Reviewer and `ecc:silent-failure-hunter`. Accepted and fixed
  (7a75f14, regression tests 566ba01): rows of different vehicle types
  summed as one total (alternatives, now never totalled); empty assistant
  content sent as null; a reply with no choices escaped `run()`
  (`MalformedReply`); a cut batch while already forced looped until tokens
  or time; writer skipped on a retried finish; `compact` dropped
  `candidates: []`; missing usage counted as 0 tokens; failed fallback left
  no step; retry detail; `model=` on generations. Dismissed with evidence:
  "empty rows let an amount through" (probe: rejected); "guard ignores
  provision text" (by design, §17.3; plan wording fixed); others without
  evidence. Round 2 on the fix diff: no new high or medium.
- 4f, first run (`eval/reports/agent-smoke-20261224T051159Z.json`): 0/10
  answered, 7 `rejected`, 3 `tokens`. Cause found from the rejections
  (`agent-smoke-20261224T051426Z.json`): the model put readable citations
  in `finish.citations` and the guard took only provision ids (F001's
  answer was correct); lookup results were ~11k chars for 3 behaviors.
  Fixed (86266bc, regression tests 9293650): readable citations parsed to
  ids, `finish` field descriptions, model view without provenance or
  duplicate ids.
- 4f, rerun (`agent-smoke-20261224T052044Z.json`, gpt-4.1-mini, 40 calls,
  144k prompt / 8k completion tokens billed): 8/10 answered; F totals 4/6
  equal gold (F004, F006 picked a wrong record: the step 0 ranking gap,
  step 6 work); C005, C006 `rejected` because the model computed
  differences itself (the guard did its job). Steps 4–8, tokens 6.6k–29.6k
  (none over 30k), answers 11–19 s, fallbacks 26–39 s; prompt cache hit
  from the second call (about 50–70% of prompt tokens); Azure accepted
  `strict: true`. Budget kept as is: nothing to park.
- Known, for step 6: the prompt must stop the model computing differences
  and must pick by `behavior_text`; F002 used 29.6k tokens in 8 steps, so
  the budget is tight on 4-behavior questions; dev only, no result claim.

Decisions (auto, 2026-12-24, open to the user's change):

- A tool step is one tool call, not one LLM turn — the SPEC says "8 tool
  steps" and sized `lookup_violation` (1–4 behaviors) to fit it; frameworks
  count turns instead (OpenAI Agents SDK `max_turns`, smolagents
  `max_steps`), which lets parallel calls slip past the budget.
- Retries in the loop with `max_retries=0` on the SDK — an SDK retry can
  honour a long `Retry-After` and sleep through the 45 s budget, and the
  loop's own retry can be fault-injected.
- The guard checks against the evidence of this run, not `verify_answer`'s
  single `as_of` — a comparison cites rows from several periods.
- After the survey: forced `finish` on the last step, `resolve_date` in
  code first, repeated-call memo and stuck stop, compact results for the
  model, strict schemas, cache-friendly prompt order, budgets checked
  before acting. Not taken: a planning step every n steps (smolagents
  `planning_interval`; 8 steps is too short), context compaction by an LLM
  summary (one more call and a new place for numbers to drift), a framework.

Carried to later steps (from the survey):

- Step 5: SSE events are the `Step` stream as is; the forced-`finish` and
  `stuck` reasons reach the client as event fields.
- Step 6: `CachedChat` for tool replies must key on the repeat index, or
  pass^3 on dev measures one run three times; report `cached_tokens` and
  cost per question beside latency; ablations `prefill_date` on/off and
  forced `finish` on/off on dev before the single test run.
- Step 6: report the share of runs that end by forced `finish`, by reason,
  so a high answer rate bought by forcing is visible.

### Step 5 detail: router, `/api/agent`, SSE (planned 2026-12-24)

Authority: SPEC §17.2 (two intents route `/api/ask` to the agent, no extra
LLM call; `POST /api/agent` for eval and debugging), §9 (request, response
and SSE shape), §17.4 (budgets, fallback note, one span per step), §11.6
(router accuracy: C and F to the agent, A, B, D, E to the fast path),
§17.7 (router ≥ 95%, fallback ≤ 5%, p95 ≤ 30 s), §8.2/§8.4 (CORS, rate
limits, budget). Size large; risk tier high (a new public endpoint that
spends LLM budget; fines reach users) → `cap:security-review` on the diff.

Facts (read 2026-12-24):

- `query_understanding.py`: `INTENTS = (fine_lookup, compare_over_time,
  rule_question, out_of_scope)`, `PROMPT_VERSION = "qu-v1"`; an unreadable
  reply becomes `rule_question`. `compare_over_time` already drives E11's
  compare period (`generate.py:196`, test `test_m7_e11.py`).
- `Pipeline.answer(question, current, as_of, on_token, on_retry)` calls
  `understand()` itself (`generate.py:256`); there is no way to pass a
  query already understood, so routing in front of it would cost a second
  understanding call.
- `api/main.py` (772 lines): `/api/ask` is a sync handler; one
  `BoundedSemaphore` slot (`max_concurrent_asks` 4, shared with `/mcp`
  rerank tools), per-IP limiter (10/min, 20/day), global daily cap 100;
  SSE runs the pipeline in a thread, events `token`, `retry`, `done`,
  `error`; a client gone stops the pipeline at its next token by raising
  `_Disconnected` from the callback.
- Loop: `Agent(ctx, driver, fallback, writer=, budget=).run(messages,
  current, as_of, on_event)` → `AgentResult(status answer | refusal |
  fallback, text, rows, total, citations: provision ids, steps, tool_steps,
  usage, timings, fallback_reason, fallback: Generated | None)`.
  `on_event(Step)` fires once a step has ended; nothing fires when a tool
  starts. An exception raised by `on_event` leaves `run()` unhandled (only
  `_Stop` is caught), so it can stop the loop the way `_Disconnected` stops
  the fast path. `AgentResult` has no applied period; the prefilled
  `resolve_date` envelope holds it.
- `tracing.py`: `record_agent(trace_id, question, result)` already writes
  one root plus one child per step (step 4); `/api/ask` does not call it.
- Agent context: `pipeline_context()` builds `behavior_matcher` over 2,303
  records, ≈ 865 s on CPU without `data/processed/e`; the Dockerfile does
  not copy that cache. `/mcp` already loads its context in a background
  thread (`_load_mcp_context`).
- Driver: `eval/agent_smoke.py` reads `AZURE_OPENAI_DRAFT_DEPLOYMENT`
  (gpt-4.1-mini); the model choice itself is step 6.
- SPA `web/src/lib/sse.ts` parses `token`, `retry`, `done`; handling of
  unknown events is checked in 5a, not assumed.

Design:

- Router (`query_understanding.py`, prompt `qu-v2`): add `multi_violation`
  ("hỏi tổng mức phạt khi có từ hai hành vi vi phạm"); `comparison` is the
  existing `compare_over_time` (Q3). `ROUTED = {"multi_violation",
  "compare_over_time"}`. `Pipeline.answer` gains `query: Query | None =
  None`: given, it skips `understand()`; omitted, the code path is the same
  as today, so v2 behaviour changes only through the prompt.
- `/api/ask`: understand once in the handler thread; a routed intent, with
  the agent enabled and its context ready, runs the agent and returns the
  agent shape; any other intent calls `answer(..., query=q)`. The fallback
  the loop calls is `answer` with the same `query`, so a fallback costs no
  second understanding call either. Agent disabled or still warming → the
  fast path, `route: "fallback"`, reason `warming_up` / `disabled`, logged
  and traced.
- `POST /api/agent` (`AgentRequest`): `messages` with exactly one item,
  `role: "user"`, content 1–1000 chars, same blank and NUL rules as
  `question`; `stream: bool`. Wider history (assistant turns) waits for
  M9b: accepting client-written assistant turns now would let a caller
  plant fake tool results. Not ready → 503 "warming up", `Retry-After: 30`;
  disabled → 404.
- Response (`AgentResponse(AskResponse)`): `route: "agent" | "fallback"`,
  `rows`, `total`, `steps: [{tool, args, status, ms}]` (only `kind ==
  "tool"` steps; model calls stay in the trace), `fallback_reason`.
  `citations` built from the agent's provision ids with the records and
  history of the run's evidence, same `Citation` model; `structured` null;
  `as_of_used` / `as_of_until` from the prefilled `resolve_date`
  (`AgentResult.period` added); `confidence` low for refusal. A fallback
  returns `respond(gen)` plus `route: "fallback"` and the §17.4 note line
  in front of the answer.
- SSE: the loop emits `Step(status="running")` before each tool runs
  (`ended == started`); the API maps it to `step_start {index, tool,
  args}` and the ended step to `step_end {index, tool, status, ms, forced,
  reason}` (forced `finish` and `stuck` visible, step 4 carry-over; as
  built, `step_end` has no `reason`: `stuck` and forced stops are the
  `fallback_reason` in `done`). The
  agent text arrives whole in `done` (no `token` events: `finish` text is a
  tool argument); a fallback streams the fast path's `token` events. A
  client gone raises `_Disconnected` from `on_event`, so the loop stops at
  its next step.
- Module split: request/response models, `agent_response()` and the routed
  runner move to `src/luatgt/api/agent.py`; `main.py` keeps routes and
  limits (it is near the 1k-line mark).
- Context: one background loader builds the matcher once; the agent context
  uses the API pool's history, `/mcp` the reader role's, both from one
  `ToolContext` via `dataclasses.replace`. `current` is set per request.
- Limits: the agent holds one slot for its whole run (≤ 45 s + fallback);
  per-IP and daily caps as `/api/ask`; an agent ask counts as one ask
  (Q4). Kill switch `LUATGT_AGENT=0`; the driver deployment from
  `AZURE_OPENAI_AGENT_DEPLOYMENT`, unset → agent disabled with a startup
  warning (fast path unchanged).
- Tracing: `record_agent` on the same `trace_id` as the ask record, with
  `route` and `fallback_reason` in metadata.

Tasks:

- 5a: Pre-flight read of `web/src/lib/sse.ts` (unknown events dropped or
  fatal?) and the v2 intent mix on dev; record in this section.
- 5b: Test-author writes failing tests from §9, §17.2, §17.4 (FakeChat,
  FakeToolChat, fake context; no Azure): routed vs not-routed intents, one
  understanding call per ask (call count), agent shape fields, fallback
  shape and note, `/api/agent` validation (two messages, assistant role,
  blank, NUL, 1001 chars → 422), warming 503, disabled 404, SSE order
  `step_start` < `step_end` < `done`, disconnect stops the loop, slot
  released on every exit path, limits and daily cap spent once.
- 5c: Implement: intent + prompt `qu-v2`; `answer(query=)`; loop `running`
  event and `AgentResult.period`; `api/agent.py`; routes; shared context
  loader; settings and kill switch; `.env.example` names only.
- 5d: Router check on dev (intent call only, v2 dev + F dev): accuracy by
  group against §11.6; below 95% → tune the prompt on dev only. Report in
  `eval/reports/`; the test-split number is step 6.
- 5e: Local smoke through the API (uvicorn, 3 F + 2 C dev questions, JSON
  and SSE): shapes, step events, latency; FakeChat run of the same in CI.
- 5f: Reviewer + `cap:security-review` (new public route, user text into
  the loop, budget spend), then `bash scripts/check.sh`.

Proof: 5b suite green; one-call understanding asserted; router report on
dev ≥ 95% or a recorded gap; smoke transcript; check.sh green.

Results (2026-12-24):

- 5a: the SPA (`web/src/lib/api.ts:31-34`) acts on `token`, `retry`, `done`,
  `error` and ignores other events, so `step_*` events break nothing before
  step 7.
- 5b: Test-author (fresh context) wrote 68 tests (dd762f5); all 68 passed
  on the first run of the implementation (00acc3a). One step 4 test was
  updated to the new event contract (running events before ended steps).
- 5d (`eval/reports/router-dev-20261224T084738Z.json`, 251 dev questions,
  the answer deployment): router accuracy 0.972 (A 0.958, B 0.930, C, D, E,
  F 1.0); 0.940 with the first `qu-v2` wording, whose misses were past-date
  questions read as `compare_over_time` (11) and one behavior written
  "A hoặc B" read as `multi_violation` (4). The 7 left are all of the
  second kind. Dev only; the test number is step 6.
- 5e (`eval/reports/api-smoke-20261224T085109Z.json`, real app, Azure,
  local corpus, driver gpt-4.1-mini): 5/5 status 200 on route `agent`
  (3 F, 2 C; JSON and SSE; `/api/ask` and `/api/agent`), 9–22 s; F totals
  2/3 equal gold (F002 picked a wrong record: the step 4 ranking gap, step 6).
- 5f: Reviewer: no high or medium finding. Security review: no critical or
  high; its medium (an agent ask counts once in the daily cap) is the
  user's Q4 answer, revisited in step 6. Two lows fixed with regression
  tests (ff96e95): the fallback note now leads the streamed tokens, and a
  refused fallback gets no note. Lows left: a failed background load never
  retries (agent and `/mcp` stay "warming up" until restart; step 8 health
  check), a disconnect is seen at the next step only, duplicate `_related`.
- `bash scripts/check.sh`: 1500 passed, 14 skipped; ruff, mypy clean.

Not in step 5: SPA rendering of the new events and table (step 7); model
choice and v2 rerun with `qu-v2` (step 6); shipping the match cache in the
image (step 8).

### Step 6 detail: eval runs and results (planned 2026-12-24)

Authority: SPEC §11.6 (v3 metrics, comparisons), §17.7 (targets), §11.4
(test once per milestone, paired bootstrap, non-inferiority margin fixed
before the run), §17.4 (three model configurations, hybrid writer), §11.2
(latency, cost). Size large; risk tier high (numbers reported in README and
results) → profile route: `ecc:rag-pipeline-reviewer` plus Reviewer on the
diff; second-model review of the final numbers suggested to the user.

Facts (read 2026-12-24):

- v3 (`eval/data/luatgt-temporalqa-v3.jsonl`, group = first letter of `id`):
  dev A 71, B 57, C 27, D 35, E 21, F 40; test A 35, B 28, C 13, D 18,
  E 11, F 40. Groups A–E are v2 unchanged.
- `run_eval.py --config B0|B1|E1..E12`; the test guard `_tested_before` keys
  on (config, split, dataset sha256), so E12 on v3 test is a new, allowed
  run. Base test runs on v2: `E11-test-20261208T020430Z`,
  `E12-test-20261208T081112Z` (latest).
- `compare.py RUN BASE` pairs per-sample scores by id; `eval/metrics/ci.py`
  `paired_bootstrap_diff` resamples single questions (no clusters).
- `AgentResult.timings` holds only `total`; every `Step` has `kind`
  (llm | tool | check | fallback), `started`, `ended` and tokens, so a
  per-stage split needs no loop change.
- `CachedChat` keys on (model, messages): a repeat run of the same question
  hits the cache and measures one run three times (step 4 carry-over).
- `eval/judge.py` already prices gpt-4.1-mini and stops at `--max-cost`.
- Carried in: prompt must stop the model computing differences (C005,
  C006) and must pick by `behavior_text` (F002, F004, F006: the ranking
  gap); budget tight on 4-behavior questions (F002 29.6k tokens); router
  dev 0.972 with `qu-v2`; Q4 (an agent ask counts once) is revisited here.

Learned from open-source evals (survey 2026-12-24): τ²-bench
(sierra-research/tau2-bench) grades outcome as a product of checks and
counts infrastructure errors as failed trials in pass^k (`C(c,k)/C(n,k)`);
an audit (arXiv 2507.02825) found a do-nothing agent scoring 38% on one
τ-bench domain; a τ²-bench release fixed `25` vs `25.0` comparing unequal;
HAL (arXiv 2510.11977) reports accuracy against cost as a Pareto table and
reads logs with an LLM to find odd behavior; Miller (arXiv 2411.00640)
pairs per question and clusters the standard error when questions share a
source; small samples make CLT intervals too narrow (arXiv 2503.01747).
Already matching: outcome-graded exact match, evidence recall as an
agentevals-style `superset` match, paired bootstrap, failure classes that
split retrieval from picking (LegalBench-RAG's point). Not taken: HAL's VM
harness, LLM-judged trajectories, user simulation (M9b).

Design:

- `eval/run_agent_eval.py`: configs `A41` (gpt-4.1 drives and writes),
  `AMINI` (gpt-4.1-mini), `AHYB` (mini drives, 4.1 writes `finish`). Each
  runs the whole system over a v3 split: router (`qu-v2`) → agent for
  routed intents, E12 for the rest, as `/api/ask` does; output in
  `eval/reports/<config>-<split>-<ts>/` in the `run.json` shape
  `compare.py` reads, plus a per-question trace (steps, route, fallback
  reason, usage incl. cached tokens, stage times). Same test guard.
- Scoring: group F total fine accuracy = exact (fine min, max, points),
  numbers compared as integers; other groups by the existing `score`.
  Evidence recall, steps, tool errors, budget hits, blocked numbers,
  fallback rate, forced-`finish` share by reason, failure class per wrong
  F/C answer (§11.6 list), p50/p95 per path and per stage (llm, tool,
  check, fallback), tokens and USD per question.
- Repeats (dev): `--repeat 3` adds the repeat index to the cache key; an
  infra error (429, timeout after retries) is a failed trial; report
  pass@1 and pass^1..pass^3.
- Grader sanity (no LLM calls): a null run (empty answer, refusal, fallback
  with no total, points null on a post-2025 question) scores 0 on F, and
  `25` equals `25.0`.
- Selection (§11.4), fixed here before any test run: reference `A41`;
  metric group F total fine accuracy on v3 test; margin −5 points on the
  one-sided 95% lower bound of the paired difference; among acceptable
  configs the cheapest USD per question wins. Reported with a cost–accuracy
  table (HAL style) over the three configs.
- Comparisons on test (§11.6): chosen config vs E12 on F (new E12 v3 test
  run, the `/api/ask` baseline); vs `E11-test` on C; whole system vs
  `E12-test` on v2 groups A–E. Bootstrap unit: clusters of shared gold
  provisions for F and C (Q5 A, §11.4), per-question CI beside it.
- Latency: in-process on this machine, LLM on Azure, tools on local CPU;
  labeled so; the served number is step 8.
- Cost cap: `--max-cost` per run as in `judge.py`; estimate printed first.

Interface (the Test-author's contract; pure functions, no LLM, no network):

- `eval/metrics/agent.py`:
  - `TOTAL_KEYS = ("fine_min", "fine_max", "points")`.
  - `total_correct(got: Mapping[str, Any] | None, gold: GoldTotal) -> float`:
    1.0 when every key matches, else 0.0. A number matches when equal as a
    number and integral (`25 == 25.0`; `25.5`, `"25"` and `True` do not
    match 25); `None` matches only `None` (gold points null before
    2025-01-01). `got` None or missing a key → 0.0.
  - `evidence_recall(gold_ids: Sequence[str], seen_ids: Iterable[str]) ->
    float | None`: share of distinct gold ids in `seen_ids`; None when
    `gold_ids` is empty.
  - `stage_times(steps: Iterable[Any]) -> dict[str, float]`: sum of
    `ended - started` per `kind`; keys `llm`, `tool`, `check`, `fallback`
    always present (0.0 when absent), rounded to 3 places; an unknown kind
    raises ValueError.
  - `pass_at_k(n: int, c: int, k: int) -> float` = `1 - C(n-c,k)/C(n,k)`;
    `pass_hat_k(n: int, c: int, k: int) -> float` = `C(c,k)/C(n,k)`
    (τ-bench); both raise ValueError unless `1 <= k <= n` and `0 <= c <= n`.
  - `consistency(trials: Mapping[str, Sequence[bool | None]], k: int) ->
    float`: mean over questions of `pass_hat_k(n, c, k)`, `c` = count of
    True; None (an infra error: 429 or timeout after retries) counts as a
    failure; every question needs the same `n`, else ValueError; empty
    mapping → ValueError.
  - `FAILURE_CLASSES = ("gold_not_in_candidates", "not_picked",
    "wrong_record_data", "wrong_total", "finish_rejected", "fallback")`.
  - `failure_class(*, status: str, fallback_reason: str | None, gold_rows:
    Sequence[GoldRow], candidate_ids: Collection[str], picked:
    Sequence[Mapping[str, Any]], total_ok: bool) -> str | None`: None when
    `total_ok`. Else the first that holds: status `fallback` with reason
    `rejected` → `finish_rejected`; status `fallback` → `fallback`; a gold
    provision not in `candidate_ids` → `gold_not_in_candidates`; a gold
    provision not among `picked[*]["provision_id"]` → `not_picked`; a picked
    row of a gold provision whose `fine_min`, `fine_max` or `points`
    differs from its gold row (compared as in `total_correct`) →
    `wrong_record_data`; else `wrong_total`. A refusal flows through the
    provision checks (it picks nothing).
  - `Candidate(lower: float | None, usd_per_question: float)` (frozen) and
    `select_config(results: Mapping[str, Candidate], reference: str,
    margin: float = -0.05) -> str`: the reference is always acceptable
    (its `lower` is ignored); another is acceptable when `lower is not
    None and lower > margin`; the cheapest acceptable wins; a cost tie
    goes to the reference, then to the name in sorted order; a reference
    missing from `results` → ValueError.
- `eval/metrics/ci.py`:
  - `provision_clusters(samples: Iterable[tuple[str, Sequence[str]]]) ->
    dict[str, int]`: question id → cluster number, clusters = connected
    components of "shares a gold provision" (transitive); a question with
    no gold ids is its own cluster; numbers 0, 1, 2… by the first member
    in sorted id order.
  - `cluster_paired_bootstrap_diff(a: Sequence[float], b: Sequence[float],
    clusters: Sequence[Hashable], n_resamples: int = 1000, seed: int = 0,
    level: float = 0.95) -> tuple[float, float, float]`: point =
    `mean(a) - mean(b)`; each resample draws whole clusters with
    replacement (as many as there are clusters) and takes the mean
    difference over all their items; percentile CI. Same seed → same
    result; one cluster → low = high = point; unequal or empty lists or a
    `clusters` length mismatch → ValueError.
- Total from text (Q7 A, round 2 of the Test-author), in
  `eval/metrics/agent.py`:
  - `parse_total(text: str, as_of: date) -> dict[str, int | None] | None`
    with keys `TOTAL_KEYS` (rule v2, SPEC v0.28; v1, "the last 'tổng'
    window", misread 4 of 40 correct dev answers: points in the next
    sentence, or a total sentence without "tổng"). Text is NFC-normalized
    and split into sentences at each newline and each "." not between two
    digits (so `4.000.000` stays whole); empty sentences are dropped. VND
    and points amounts come from `luatgt.generation.numbers.parse_amounts`
    per sentence. The total sentence is the first sentence holding the
    largest VND amount of the text; no VND amount anywhere → None.
    `fine_max` = that amount; `fine_min` = the VND amount right before it in
    that sentence when it is not larger, else `fine_max`. `points` = the
    first points amount of the total sentence; else 0 when the text says
    "không bị trừ điểm" or "không trừ điểm" (case-insensitive); else the
    last points amount of a sentence with no VND amount; else 0 when
    `as_of >= 2025-01-01`; else None.
  - `score_total(sample: Sample, text: str) -> float | None`: None unless
    `sample.category == "F"`; else `total_correct(parse_total(text,
    sample.as_of), sample.gold_total)`.
  - `eval.run_eval.score` adds `scores["total_fine_accuracy"]` =
    `score_total(sample, answer.text)` (None outside F); `eval.report`
    `METRICS` lists `total_fine_accuracy`, so summaries, `compare.py` and
    `rescore.py` carry it; earlier metrics and their values unchanged.
- `luatgt.llm.CachedToolChat(inner: ToolChatModel, path: Path, repeat:
  int = 0)`: a `ToolChatModel`; key = sha256 of JSON `[name, repeat,
  messages, tools, tool_choice]` (timeout not in the key); a hit returns an
  equal `ToolReply` (content, tool calls, token counts) without calling
  `inner` and counts `hits`; a miss calls `inner`, stores atomically (as
  `CachedChat`) and returns its reply; an exception from `inner` is
  raised and nothing is stored; two `repeat` values never share an entry;
  `name` and `usage` are the inner model's.
- Token budget (Q8 A, round 4 of the Test-author), `luatgt.agent.loop`:
  `Budget.tokens` (30k) is compared with the tokens used so far = the sum
  over model calls of `prompt_tokens - cached_tokens + completion_tokens`,
  plus the estimate kept for calls whose server reported no usage (as
  today). Before each call the loop stops with reason `tokens` when used +
  the next call's estimate exceeds the budget; the estimate is the new text
  since the last call (characters / `CHARS_PER_TOKEN`) when the last call
  reported `cached_tokens > 0`, else the last prompt plus that new text (as
  today). After each call it stops with `tokens` when used exceeds the
  budget (as today). With `cached_tokens` 0 everywhere the behavior is
  exactly today's. `AgentResult.usage` keeps its four sums unchanged
  (`prompt_tokens`, `completion_tokens`, `cached_tokens`, `llm_calls`).
- `Agent(..., force_finish: bool = True)`: False never sends the forced
  `finish` tool choice (the step budget then ends the run with reason
  `steps`); True is today's behavior.
- `eval/run_agent_eval.py`: `CONFIGS = {"A41": ("answer", None), "AMINI":
  ("draft", None), "AHYB": ("draft", "answer")}` (driver, writer: the
  deployments `AZURE_OPENAI_ANSWER_DEPLOYMENT` = gpt-4.1 and
  `AZURE_OPENAI_DRAFT_DEPLOYMENT` = gpt-4.1-mini); CLI `--config`,
  `--split`, `--repeat N` (dev only), `--ids` (dev only), `--max-cost`,
  `--no-prefill-date`, `--no-force-finish` (dev only), `--allow-test-rerun`;
  tested by the Builder with fakes, not by the acceptance suite.

Tasks:

- [x] 6a. Tests first (0a93f48: 70 tests by the Test-author, Sonnet,
  own worktree, tt_guard ok; built in 5087ec5, 95/95 pass on the first
  run; check.sh 1595 passed, 14 skipped). Tests first: scorer (F exact match, int/float, null run = 0),
  pass^k estimator and infra-error rule, repeat-aware cache key, stage
  split from `Step`, failure classes, selection rule on fixture numbers,
  (Q5) cluster bootstrap.
- [x] 6b. Done: Q7 A parser `parse_total` (Test-author round 2, d30ec3b,
  38 tests, tt_guard ok; built in a1979d9, 38/38 first run; reads all 6
  F answers of the step 4 smoke equal to the structured total); runner
  61e870f + e225dc9 (fast path on ONNX int8, as `E12-test`), 15 Builder
  tests with fakes; check.sh 1648 passed, 14 skipped. Smoke (AMINI, dev
  F001 F002 A001, scratch folder, not a result): routes right, F001 total
  1.0 in 11 s, F002 `finish_rejected` then fallback (the step 4 F002 gap),
  A001 fast 1.0; 0.035 USD. Build `eval/run_agent_eval.py` and the report additions; reuse
  `run_eval.score`, `report`, `compare`.
- [x] 6c. Done (2026-12-25; results in 6c-matrix and 6c-points). Waste checks first: cost cap now on
  billed usage (8d76059), `--groups` (dev only), sequential runs only
  (shared caches, 429s); parser rule v2 (Test-author round 3, ab04ec1:
  v1 misread 4/40 correct answers; v2 agrees with the structured total on
  36/36). Dev C+F, AMINI, 67 questions (Lead reviewed every wrong row):
  v1 C 0.52 F 0.775 (4 `tokens`) → v2 (pick by behavior and vehicle, date
  each period) C 0.81 F 0.825 but 14 `tokens` (96% `detailed` lookups) →
  v3 (concise) C 0.81 F 0.70, 17 `tokens` (limit 10–20 in 21/55 calls) →
  v4 (default limit) C 0.89 F 0.775, 10 `tokens` → Q8 A budget on
  uncached tokens (Test-author round 4, 8599af7; a6202f8):
  `AMINI-dev-20261224T154324Z` C 0.89 [0.74, 1.0], F 0.85 [0.75, 0.95],
  0 `tokens`, fallback 9% (6 `rejected`: guard refusals), vs v1 C +0.37
  [0.19, 0.56], F +0.07 (inconclusive). Billed so far ≈ 1.9 USD.
  The 6 rejected finishes (all C, `compare_over_time`, 7–8 tool steps,
  replayed from cache): the old period was read with `search_provisions`
  and `get_provision` only, never `lookup_violation` at an old `as_of`,
  so the finish cited invented `result_id`s and amounts the guard cannot
  ground (C036: a citation without its document number). The guard is
  right (agent.md: every amount from a `lookup_violation` `result_id`);
  the step budget was spent, so no retry was left. agent-v5 (rule 6
  spelled out: `lookup_violation` per period, no invented ids), group C,
  3 repeats: C 0.78/0.85/0.89 vs v4 0.89/0.85/0.85, pass^3 0.70 vs
  0.81, fallbacks 14/81 (8 rejected, 6 steps) vs 16/81 (14 rejected, 2
  steps); 57/81 and 60/81 runs end at 8 steps. v5 not kept (reports
  `AMINI-dev-20261224T160602Z`, `T161852Z`, `T162908Z`). Billed ≈ 2.5
  USD. The step budget is the limit on group C: Q9 (parked).
  Q9 A: `compare_periods` (6c-cp below), then dev C with 3 repeats
  against the agent-v4 baseline `AMINI-dev-20261224T162908Z`.
  Next: the matrix
  (3 configs × 3 repeats, whole dev) and the two ablations; E12 on dev F
  for the dev-side gap. Dev tuning (dev only): prompt fixes for C005/C006 and the
  `behavior_text` pick; ablations `prefill_date` on/off and forced
  `finish` on/off; 3 repeats per config; failure classes pre-labeled by an
  LLM, checked by the Lead on every wrong answer.
- [x] 6c-cp. `compare_periods` (Q9 A, SPEC v0.30, agent.md §17.3):
  - `ComparePeriodsArgs(behavior: Behavior, vehicle_type: VehicleType |
    None = None, date_from: date | None = None, date_to: date | None =
    None, limit: int = Field(3, ge=1, le=5))`, extra forbidden;
    `date_from > date_to` → validation error (an error envelope via
    `call`).
  - Window `lo = date_from or ctx.earliest`, `hi = date_to or
    ctx.current`; a window wholly outside `[ctx.earliest, ctx.current]`
    → `not_found` with a hint.
  - Pool per day `d`: records valid at `d` (`valid_from <= d <
    valid_to`) whose `vehicle_type` is the asked one or None (as
    `lookup_violation`). Boundaries: `lo` plus every `valid_from` and
    `valid_to` of the vehicle-filtered records with `lo < b <= hi`,
    sorted. Period i runs from boundary i to the day before boundary
    i+1 (the last one to `hi`). Each period: `ctx.match(behavior,
    pool(start), limit)`.
  - Adjacent periods with the same candidate `result_id` list (same
    order) merge into one; `to` takes the later end.
  - Data: `{"behavior": str, "results": [{"from": iso, "to": iso,
    "status": "ok" | "not_found", "candidates": [concise candidate as
    lookup_violation's]}]}`, oldest first; provenance: each distinct
    record once. No candidate in any period → `not_found` (data kept).
    `result_id` = `_call_id("compare_periods", args)`.
  - In `TOOLS` and `PUBLIC_TOOLS` (MCP lists it, schema and docstring
    as the others). `Evidence.add` takes `result_id`s from
    `compare_periods` as from `lookup_violation`; the guard's "not
    returned" problem names both tools.
  - Prompt agent-v6 (v4 + rule 6: cross-period questions call
    `compare_periods` once per behavior, pick the right candidate in
    each period, rows = those `result_id`s, period dates from the
    picked record's `valid_from`/`valid_to`). agent-v5 is not reused.
  - Proof: unit tests (boundaries, merge, vehicle filter, window,
    not_found, args errors, guard accepts its ids, MCP lists it); dev
    C 3 repeats vs `T162908Z` (C fine accuracy per repeat, pass^3,
    fallbacks, runs at 8 steps); dev F 1 run to check no regression.
  - Built (488d999, 68d0364): 37 new tests, 7 pinned tool-set tests
    updated; review (Reviewer, `ecc:security-reviewer`): the tool now
    takes an MCP busy slot, at most 12 periods, one match per distinct
    pool; check.sh 1700 passed.
  - Dev C, AMINI, 3 repeats each (27 questions, 81 runs):

    | prompt | C per repeat | pass^3 | fallbacks | at 8 steps | USD |
    |---|---|---|---|---|---|
    | v4, no tool (`T162908Z`) | 0.89 / 0.85 / 0.85 | 0.81 | 16 | 60 | 0.42 |
    | v6, tool (`T170742Z`) | 0.81 / 0.78 / 0.74 | 0.67 | 5 | 6 | 0.32 |
    | v7, tool (`T172842Z`) | 0.67 / 0.67 / 0.70 | 0.52 | 4 | 4 | 0.36 |

    Dev F, v6 (`T172059Z`): total 0.88 [0.75, 0.97], fallback 0%
    (v4 C+F run: F 0.85). v6's new wrong rows: C032 (picks the 2016
    period for "trước đây", gold the one before today's), C022 (year
    only, not dd/mm/yyyy), C009 (adds fines of a neighbour behavior).
    v7 (one call per violation, "trước đây" = one period back, full
    dates) made C worse; not kept (prompt back to v6). Premise tested:
    fewer fallbacks do not mean higher accuracy here, since a v4
    fallback is answered by the fast path and scored (C028: rejected,
    1.0). Two prompt fixes failed on one assumption: stop tuning, Q10.
    Billed ≈ 3.6 USD in all.
  - v8 (2026-12-24, user: "team làm như đề xuất đi", after an
    open-source survey: FiscalQA Pro arXiv 2608.09393, German statutory
    QA arXiv 2605.23497, SAT-Graph API arXiv 2510.06002, Anthropic
    "Writing effective tools for agents": code picks the version by
    date, the LLM only reads intent and writes; return only relevant
    results). Changes, prompt otherwise as v6:
    - `ComparePeriodsArgs.scope: Literal["all", "previous"] = "all"`.
      `all`: every period in the window, as today. `previous`: after
      merging, only the last period (the one ending at `hi`) and the
      latest earlier period whose first candidate's `result_id`
      differs from the last period's first candidate (status `ok`);
      one period when there is none. Oldest first.
    - `limit` default 2 (bounds 1..5 unchanged).
    - Each `compare_periods` candidate gains `period_text`, written by
      code from the record's own validity: "từ dd/mm/yyyy đến
      dd/mm/yyyy" with the end = `valid_to` − 1 day, or "từ dd/mm/yyyy
      đến nay" when `valid_to` is None or after `ctx.current`.
      `lookup_violation` candidates are unchanged.
    - Prompt agent-v8 rule 6: "hiện nay so với trước đây" without a
      start date → `scope="previous"`; a start date → `scope="all"`
      with `date_from`; write each period with the picked candidate's
      `period_text`, copied as is.
    - Stopping rule (agreed): dev C, AMINI, 3 repeats, once. Kept only
      if C mean accuracy > 0.86 and pass^3 > 0.81 (agent-v4,
      `T162908Z`); else the agent goes back to agent-v4 without
      `compare_periods` in its tool list (MCP keeps the tool), Q10 A.
      No further tuning on dev C rows.
    - Built c39d4a7, e542bd3 (Test-author round, Reviewer: no
      blockers). Result `AMINI-dev-20261224T175538Z`: C 0.74 / 0.78 /
      0.78 (mean 0.765 vs 0.864), pass^3 0.63 vs 0.81, fallbacks 6/81
      (all `rejected`) vs 16/81, 7 runs at 8 steps vs 60, 0.32 vs 0.42
      USD. Stop rule not met → reverted: the agent's `TOOLS`, prompt,
      `rows` description, guard text and `compute_total_fine` hint are
      agent-v4's again; `compare_periods` stays in `PUBLIC_TOOLS`. Proof
      of identity: dev C rerun answered 27/27 from the v4 cache (same
      text, max latency 0.31 s, no billed call). Billed ≈ 4.1 USD in
      all.
  - Step-budget ablation (user asked, 2026-12-24; `--steps`, dev only,
    commit after b611662): agent-v4, dev C, 3 repeats, 15 steps
    (`AMINI-ablate-dev-20261224T182728Z`) vs 8 (`T162908Z`): C 0.93 /
    0.89 / 0.85 (mean 0.889 vs 0.864; paired per-question difference
    +0.025, bootstrap 95% CI [−0.049, +0.123], contains 0), pass^3 0.78
    vs 0.81, fallbacks 10/81 (6 rejected, 2 steps, 1 tokens, 1 format)
    vs 16/81, mean tool steps 9.5 vs 7.5, prompt tokens per question 37k
    vs 24k (80% cached), 0.64 vs 0.42 USD (+54%), p95 17.1 s vs 15.2 s.
    Inconclusive on accuracy, more costly; fallback still above 5%. The
    §17.4 budget stays 8 (user, 2026-12-25).
- [x] 6c-matrix. Dev runs done (2026-12-25), agent-v4, 8 steps, v3 dev,
  3 repeats, clean tree at 81e5424.
  - Fixed first (94770b1): `build_e12` ran the fast path with
    `refuse_below=None`; `/api/ask` and every E12 run use 0.5. The rerun
    gives the same group C score per question and repeat as `T162908Z`.
    The 15-step and v5 to v8 runs were not rerun with the fix.
  - Mean of 3 repeats (E12: one run, `E12-dev-20261225T035753Z`). F is the
    total read from the text; "F tool" is the agent's structured total.
    USD per agent question is priced from tokens, not the Azure bill:

    | config | A | B | C | F | F tool | fallback | USD/question |
    |---|---|---|---|---|---|---|---|
    | E12 | 0.986 | 0.965 | 0.926 | 0.150 | - | - | - |
    | AMINI `T042334Z` | 0.972 | 0.930 | 0.864 | 0.833 | 0.858 | 22/225 | 0.0044 |
    | AHYB `T051216Z` | 0.972 | 0.930 | 0.864 | 0.833 | 0.858 | 22/225 | 0.0136 |
    | A41 `T053708Z` | 0.972 | 0.953 | 0.963 | 0.575 | 0.933 | 14/225 | 0.0191 |

  - Paired differences, 95% cluster bootstrap CI. F vs E12: AMINI +0.683
    [0.511, 0.798], AHYB +0.683 [0.524, 0.803], A41 +0.425 [0.268, 0.611].
    C vs E12: AMINI and AHYB -0.062 [-0.148, 0.000], A41 +0.037 [-0.025,
    0.136]; 27 questions, inconclusive.
  - A41 on F: 43 of its 51 wrong answers have the right structured total.
    Most of the 19 wrong rows read in `repeat-1` leave the total points out
    of the text; F042 states them in a later total sentence that
    `parse_total` misses (a scorer error).
  - This matters for the selection rule. On the text total AMINI beats A41
    by 0.258 (lower bound 0.098, one-sided 95%); on the structured total it
    trails by 0.075 (lower bound -0.136, below the -0.05 margin). Fixing the
    omission may change which config is chosen.
  - A and B: every question E12 gets right and an agent config gets wrong
    (A089, B038, B069) was routed to the agent as `multi_violation`. Router
    0.968 on dev; 8 questions misrouted.
  - Ablations (AMINI, C+F): no `prefill_date`: C 0.877, F 0.800, fallback
    40/201 (5 of them `llm_error`); no forced `finish`: C 0.901, F 0.833,
    fallback 50/201; with both on: 22/201. All accuracy CIs contain or
    touch 0. Both stay on, for the lower fallback rate.
  - Latency: use A41 only (no cached answers): p50 15.1 s, p95 22.7 s.
    AMINI and AHYB mix in cache hits. Fallback is above 5% everywhere.
  - Cost of the five agent runs: at most about 10 USD at list prices.
- [x] 6c-points. Q11 A built (9bbe049, 9c2a3c8; SPEC v0.32): code appends the
  computed total points when the text states the total fine without them.
  - Review (Reviewer, Sonnet, fresh context): four accepted findings on
    9bbe049. Fixed: a partial answer, alternatives, and points listed per
    violation. Left: a wrong total written by the model stays beside the
    appended line. None of these occurs in the dev answers checked. The
    review found nothing in 94770b1. 9c2a3c8 was not re-reviewed.
  - Dev replay, 3 repeats, clean tree at 9c2a3c8, mostly from the cache. F
    mean, before and after; the after number includes points written by code:

    | config | F before | F after | A, B, C | fallback |
    |---|---|---|---|---|
    | AMINI `T065243Z` | 0.833 | 0.858 | unchanged | 22/225 |
    | AHYB `T065403Z` | 0.833 | 0.858 | unchanged | 22/225 |
    | A41 `T065810Z` | 0.575 | 0.925 | unchanged | 14/225 |

  - No score got worse for AMINI and A41. About 15 AHYB runs missed the cache
    and called the models again, so a few of its answers changed for that
    reason (F002 1 to 0 in one repeat); cause not established.
  - F vs E12, 95% cluster CI: AMINI +0.708 [0.531, 0.826], AHYB +0.708
    [0.545, 0.833], A41 +0.775 [0.605, 0.889].
  - Selection rule on dev (the decision is made on test): AMINI vs A41 on F
    -0.067, one-sided 95% lower bound -0.127; AHYB -0.067, -0.129. Both are
    below the -0.05 margin, so dev points to A41, the reference.
  - `parse_total` still misreads A41's F042 (total points in a later total
    sentence). The scorer is unchanged.
- [x] 6d. Frozen (user, 2026-12-25), before any v3 test run: agent-v4, qu-v2,
  answer-v2, records-v1; 8 steps, 30k tokens, 45 s; `prefill_date` and forced
  `finish` on; fast path E12 with refusal below 0.5 and rerank pool 10;
  agent code as in 9c2a3c8. The analysis is fixed too, in
  `eval/agent_report.py`: reference A41, group F total read from the text,
  margin -0.05 on the one-sided 95% lower bound, cheapest acceptable config
  wins; then the winner vs E12 on F, vs E11 on C, vs E12 on A to E, with
  cluster intervals. One run per config; no prompt, agent or scorer change
  after the runs.
- [x] 6e. Test, once each on v3 test (145 questions), 2026-12-25, clean tree at
  6c1a120. `eval/agent_report.py` output: `m9a-comparisons.json` in
  `A41-test-20261225T070430Z`. **Chosen: A41** (gpt-4.1 drives and writes).

  | | E12 | E11 | A41 | AMINI | AHYB |
  |---|---|---|---|---|---|
  | F total (40) | 0.075 | - | 0.850 | 0.800 | 0.875 |
  | C fine (13) | 0.923 | 0.923 | 0.846 | 0.769 | 0.846 |
  | A fine (35) | 0.971 | - | 0.943 | 0.971 | 0.943 |
  | B fine (28) | 1.000 | - | 1.000 | 1.000 | 1.000 |
  | fallback (of 53) | - | - | 3 | 3 | 6 |
  | agent p95, s | - | - | 29.7 | 31.9 | 35.3 |
  | USD per question, whole system | - | - | 0.0129 | 0.0061 | 0.0098 |

  - Rule: F minus A41, one-sided 95% lower bound: AMINI -0.050, -0.143;
    AHYB +0.025, -0.077. Neither clears -0.05, so the reference stays. With
    40 questions this shows no proof of non-inferiority, not that A41 is
    more accurate.
  - §17.7 for A41 (95% cluster CI):

    | target | measured | result |
    |---|---|---|
    | F above `/api/ask` | +0.775 [0.636, 0.872] | met |
    | C not worse than E11 | -0.077 [-0.308, 0.154], n = 13 | met by the rule (CI contains 0), weak evidence |
    | invalid citations 0 | 0 of 131 on 50 agent answers (id in the corpus) | met |
    | no regression vs E12, A to E | no CI wholly below 0; A -0.029 [-0.086, 0.000] | met by the CI; test questions only |
    | router at least 95% | 100% | met |
    | fallback at most 5% | 5.7% (3 of 53) | missed |
    | agent p95 at most 30 s | 29.7 s, this machine | met, no headroom |

  - A41's 6 wrong F rows: 3 gold clause not among the candidates, 1 not
    picked, 2 fell back. A088 (A) is a fast-path question in every config,
    so its loss vs E12 is run-to-run variation, not the agent.
  - F text totals include points written by code (6c-points): without that
    sentence A41 gets 23 of 40, AMINI 31, AHYB 35.
  - Correction (6g, both reviewers, checked by the Lead): `parse_total` reads
    a total written as a sum or on two lines wrong. E12 is right on 6 of 40,
    not 3 (F047, F084, F091), E11 on 6 (F047, F091), AMINI on 33 (F079). A41
    minus E12 becomes +0.70 [0.48, 0.82]; the choice does not change. The
    scorer stays frozen for M9a; `docs/results.md` gives both counts.
  - Gap for M10: its gate (rerank at least 30% of p95) needs the fast path's
    time by stage, which these runs did not record.
  - AHYB had one `llm_error`, counted as a failed trial. Cost of the five
    runs: about 6.7 USD at list prices.
- [x] 6f. Done 2026-12-25 (SPEC v0.33; the cap is Q12). `docs/results.md` (agent section, cost–accuracy table, latency
  per stage); SPEC §11.3/§17 rows; Q4 revisit with measured cost per ask
  (the user decides).
- [x] 6g. Done 2026-12-25: findings applied to the write-up, no code change.
  Review: `ecc:rag-pipeline-reviewer` and Reviewer, fresh
  contexts; `bash scripts/check.sh`; commits.

### Step 7 redesign: user interview (finished 2026-12-25)

The user reviewed the UI and was interviewed one question at a time, in
Vietnamese, each with options and a recommendation. No
SPEC, DESIGN.md or code change for the redesign has been made. Mock-ups
(private to the user): https://claude.ai/artifact/9F4w8JPWrWc9RGjsRGjqYd
(slug `42bff22b-f5da-4fc0-97b4-a651f68c4bea`; pages "1. Cách trả lời"
and "5. Logo" to "10. Màn hình đầu"; the logo SVG sources are in `project/LogoA..D.dc.html` there).

Asked for by the user in the first feedback:

- The header bar shows the chat session's name, not "Trợ lý pháp luật giao
  thông".
- The sidebar can be collapsed and stays in place while a long chat scrolls
  (today the whole page scrolls).
- Less empty margin around the chat and easier-to-read text.
- No blue frame when the question box is focused; a shorter placeholder.
- The app is not called "LuatGT" (a working name from SPEC.md that the agent
  put on the UI without asking).
- Answers feel like a chat. Amounts are not clickable.

Answered:

1. Answer layout: prose first (result and what to note), then the details as
   a table or a list. User: "nói các câu bằng đoạn văn như A, và thể hiện
   thông tin bằng bảng như C hoặc gạch đầu dòng như B". Rule chosen by the
   agent, told to the user: one violation → prose only; several → prose +
   table; periods → prose + bullets. The prose does not repeat the rows;
   table numbers come from code, not the model.
2. Tone: follows the user's. Polite and clear by default, friendly when the
   user writes casually; no swearing, no jokes when an accident or injury is
   involved; the legal content is the same in every tone. Needs a change in
   both answer prompts (fast path and agent), then a dev rerun; if accuracy
   drops, the old prompt stays. About 2 USD and 10–25 minutes per agent dev
   run (C+F, 67 questions; estimate). Never tuned on test.
3. History: option B. Whole conversations are kept in the browser
   (localStorage), the 30 latest, with rename and delete, reopened without a
   new ask; an old session shows the date it was asked. No accounts. This is
   not follow-up understanding, which stays in M9b.
   Session name (agent's choice, told to the user): code shortens the first
   question ("Xe máy vượt đèn đỏ bị phạt bao nhiêu?" → "Xe máy vượt đèn đỏ");
   no LLM call.
4. App name: **Rành Luật**. It must suit all Vietnamese law later, not only
   traffic. TLaw was dropped: a law firm uses tlaw.vn. A quick web search
   found no product called Rành Luật; domain and trademark are not checked.
   Only the displayed name changes (UI, tab title, README); code, Azure
   resources and the LuatGT-TemporalQA dataset keep theirs. The first screen
   says that only road traffic law is covered for now.
5. Logo: **D, the open law book** (text lines on the left page, a check mark
   on the right). Stroke details can still change; a simpler version is
   needed for the 16 px tab icon.
6. Colors: **keep navy** (`#1f3a5f`, the current tokens). Green, bright blue
   and burgundy were shown on the mock-up page "6. Màu sắc" and not chosen.
7. Layout: **collapsed sidebar is a narrow icon rail** (64 px: logo, open, new
   question, history), not fully hidden; mock-up page "7. Bố cục", board A.
   The user saw the 768 px column and 17 px text there and raised nothing.
   The placeholder must be as general as possible, with no "giao thông", so
   it still fits when other laws are added: "Bạn muốn hỏi gì về luật?"
   (wording by the agent). The first screen still states the current scope.
8. Agent steps: option B (mock-up page "8. Các bước tra cứu"). While it runs,
   one line that changes in place ("Đang tra lỗi cầm điện thoại khi lái…");
   after, a small line "Đã tra cứu n bước trong t giây" that opens the list.
   SPEC §17.6 now asks for an open list while running: needs a SPEC change.
9. Badge "✓ n/n căn cứ đã đối chiếu": **dropped** (option B, mock-up page
   "9. Nhãn đối chiếu"). It is always n/n, because a failed check never
   reaches the user, and it can read as "surely correct". Instead the opened
   steps list ends with "Đối chiếu câu trả lời với n căn cứ". That check is
   not an SSE step today (`step_event` sends tool steps only), so the web adds
   the line for an accepted agent answer. Needs a SPEC §17.6 change.
10. First screen (mock-up page "10. Màn hình đầu"): the heading is "Chào bạn,
   bạn cần tra luật gì?" (user: general, for the future too), with one small
   note under it on what the app covers now: "Hiện Rành Luật mới trả lời về
   luật giao thông đường bộ." The note is temporary: its own string, removed
   when other laws are added. **No example questions** (user: "bỏ luôn gợi ý
   các câu hỏi"); today's three buttons and their tests go. The
   question box is in the middle, under the note (option A), and moves to the
   bottom on the first ask.

11. Applied date: **not on every answer** (user, 2026-12-25). Agent's rule:
   nothing when the question is about today; when it is about another time,
   the prose names that time ("Vào tháng 3/2021, …"), so a misread date is
   still visible and US-02 AC2 (vague dates) holds.
12. Feedback buttons: redesign asked for ("nhìn nó hơi lạc quẻ"). Mock-up page
   "11. Thích và chi tiết nhỏ": A thin line icons without a border
   (recommended), B a short text question with Có / Không. **A chosen.**
   "Thích" sends at once and says thanks; "không thích" opens an optional
   comment box.

Proposed by the agent, in the summary the user saw, no objection:

- Column 768 px (now 720), text 17 px (now 16), text edge aligned with the
  question box.
- Focus: the box's own border darkens instead of the outer frame; other
  controls keep the focus ring (WCAG 2.4.7).
- The disclaimer (US-06 AC3) moves under the question box. The user then
  dropped the data date and "Mỗi câu hỏi được trả lời độc lập" (they will work
  on keeping the data current). Known effect: until M9b nothing tells the user
  that a follow-up question is read alone.
- Small citation numbers `[1]` stay and open the source panel (US-06).
- A sidebar footer line: "Dự án cá nhân, không thuộc công ty luật nào".

The interview is finished. The user approved "Step 7 detail" below and its SPEC
edits on 2026-12-25 ("okk thấy ổn đó"); SPEC v0.35.

### Step 7 detail: UI redesign + agent view + e2e (approved 2026-12-25)

Authority: the interview answers above, then SPEC §17.6, §10, §9, US-02, US-03,
US-06, US-10 with the edits drafted below, and `DESIGN.md`. Look: the mock-up
pages 1 and 5–10. Size large, risk medium; 7b is high (it can move answer
accuracy). No new dependency.

Facts (read or measured 2026-12-25):

- Baseline: 56 Vitest tests pass, oxlint clean. `web/src/lib/api.ts` drops
  `step_start` / `step_end`. `structured` is null on agent answers.
- `web/openapi.json` and `web/src/api/schema.d.ts` predate `AgentResponse`;
  no script exports the schema.
- `row_view` (`agent/guard.py:176`) has no `behavior_text` or `vehicle_type`,
  so a table has no name to show.
- `AgentResult.total` holds a partial sum when one violation has no match; a
  total row drawn from it would break US-10 AC3.
- **The evaluation reads amounts from the answer text** (§11.6 total, §11.2
  Fine Accuracy per period), and `verify` wants a citation in that text. If
  the model writes short prose only, the per-period amounts leave the text and
  group C would score wrong although the user sees them.
- `Turn.tsx` wraps the whole answer in `aria-live="polite"`; §17.6 wants
  events only.
- `e2e/mockApi.ts` sends the whole SSE body at once, so a test cannot see the
  running state.

SPEC edits, approved and applied (7a):

| Where | Now | Proposed |
|---|---|---|
| §9 | `/api/agent` response | adds `summary` (the prose) and, per row, `behavior_text`, `vehicle_type`; `answer` stays the full text |
| §10 | "Recent" lists past questions | Recent keeps the 30 latest conversations with their answers, in the browser only; rename, delete, reopen without a new ask |
| §10 | Penalty card; timeline view | One record: prose only. Several records: prose + table. Periods: prose + list. Prose never repeats the rows |
| §10 | Persistent banner | A line under the question box, always visible, without the data date (US-06 AC3) |
| §10 | (none) | Answers follow the user's tone, polite by default; legal content does not change with tone; no jokes about accidents or injuries |
| §10 | Each answer shows the applied date or period | Only when the question is about another time, inside the prose |
| §17.6 | Applied date line | Same rule as §10 |
| §17.6 | Steps block open while running | One changing line while running; then "Đã tra cứu n bước trong t giây", which opens the list |
| §17.6 | Badge "✓ n/n căn cứ đã đối chiếu" | No badge; the opened list ends with "Đối chiếu câu trả lời với n căn cứ" |
| §17.6 | Each amount links to its citation, matched span highlighted | Each row carries its citation number; amounts are plain text; no highlight |
| US-10 AC2 | Every amount "links to its citation" | Every row links to its citation; amounts still come from code only |
| `DESIGN.md` | LuatGT, 720 px, 16 px, example questions, input always at the bottom, penalty card, timeline | Rành Luật and logo D, 768 px, 17 px, no examples, input in the middle on the first screen, 64 px rail, answer table and list |

Kept because the SPEC asks for them, though the mock-ups do not draw them:
the feedback buttons (US-07) and the low-confidence warning (US-06 AC2). Both
are drawn on mock-up page 11.

Design, API:

- `finish.text` becomes the prose. The API returns it as `summary`; `answer` =
  `summary` plus one line per row written by code from the records (name,
  fine, points, dates, citation). The evaluation, MCP-style clients and old
  pages keep reading `answer`. One row adds no lines.
- `total` is null unless every named violation has a row and the text states
  the computed total (the test `with_total_points` uses, Q11 A).
- `python -m luatgt.api.openapi` writes `web/openapi.json`; a pytest fails when
  the committed file is stale.

Design, SPA:

- Shell: only the thread scrolls. Sidebar 260 px, or a 64 px rail (logo, open,
  new question, history); the choice is kept in the browser. Below 1024 px the
  menu button stays as today. Header: the conversation name.
- First screen: greeting, temporary scope note, question box in the middle; it
  moves to the bottom on the first ask (no motion with
  `prefers-reduced-motion`).
- Question box: border darkens on focus, at least 3:1 against the resting
  border; every other control keeps the focus ring.
- Answer: `summary`, then the table (real `<table>`; behavior, vehicle when it
  differs, fine, points, licence suspension when any, citation number; total
  row, or "Không tính tổng" when `total` is null) or the period list. On a
  phone the table scrolls inside its own box. Fast answers use the same view,
  from `structured`.
- Steps: pure reducer in `lib/agent.ts` (`step_start`, `step_end` by `index`);
  a failed or empty lookup says so in the opened list.
- One hidden `role="status"` region announces events only; focus stays in the
  question box; each answer has a hidden heading.
- History: `lib/history.ts`, one versioned localStorage key, 30 newest; a full
  or blocked storage drops the oldest and never breaks an ask; old
  `luatgt.recent` entries are removed. Names come from the first question by
  code.
- Fallback answers keep the §17.4 note that leads the text.

Tasks, each its own commit; tests come first from this section:

- 7a: SPEC, US and `DESIGN.md` edits as approved.
- 7b: API: row fields, `summary` / `answer`, `total` rule, schema export.
- 7c: Prompts: `agent-v9` (v5–v8 were tried in step 6) and `answer-v3` (tone, prose without row details).
  Gate, fixed now, against the current prompts on dev: group F total correct
  at most 2 questions lower of 40, group C Fine Accuracy at most 1 question
  lower of 27, no invalid citation, fallback rate not higher; fast path no
  metric more than 2 points lower. Missed → the old prompt stays and the prose
  repeats some rows. A small set of casual and polite questions is read by
  hand for tone. Agent run about 2 USD; the fast-path cost is measured on 5
  questions before the full run. **Test is not rerun**: `docs/results.md`
  must say that its test numbers belong to `agent-v4` / `answer-v2` and that
  the served prompts were checked on dev only.
- 7d: Record real answers with their events as fixtures: one F, one C, one
  fast; fallback, missing violation and refusal are edited copies, marked so.
- 7e: Shell: name, logo, tab icon, sidebar and rail, header, question box,
  first screen.
- 7f: Answers: steps line, table, list, status region; penalty card and
  timeline components removed; `/playground` states.
- 7g: History.
- 7h: Playwright with an SSE mock that pauses between events: running line then
  the opened list, focus stays, citation → panel, period list, missing
  violation without a total, fallback note, reload and reopen a conversation
  without a request, rename and delete, sidebar stays while the thread
  scrolls, keyboard-only path, axe clean at 1280 and 390 px.
- 7i: Screenshots compared with the mock-ups by eye; Reviewer in a fresh
  context; `bash scripts/check.sh` plus `npm run lint`, `npm test`,
  `npm run build`, `npm run e2e`; a last local run with one F question.

7a → 7b → 7c → 7d; 7e can run beside 7b–7d; then 7f, 7g, 7h, 7i.

Proof: US-10 AC1–AC4 each have a passing test; the 7c gate table; the commands
of 7i green; screenshots of the first screen, running, table, list, fallback
and a reopened conversation.

Not in step 7: deploy and served latency (step 8), daily units (8a),
follow-up questions (M9b).

#### 7c result, 2026-12-25

Dev, one repeat, against `eval/reports/A41-dev-20261225T065810Z` (3 repeats):

| Set (limit) | New | Baseline | Gate |
|---|---|---|---|
| Agent, F total correct (at most 2 lower) | 38/40 | 38, 36, 37 | pass |
| Agent, C fine accuracy (at most 1 lower) | 27/27 | 25, 27, 26 | pass |
| Agent, fallbacks C + F (not higher) | 1 + 0 | 2, 4, 5 | pass |
| `answer-v3` draft 1: E refusals; recall A, B, D | 17/21; 65/71, 49/57, 30/35 | 21; 70, 55, 31 | miss |
| draft 2: E; citation precision A, B, D | 20/21; 52.7, 41.8, 28.2 | 21; 55.4, 43.0, 30.2 | miss |
| draft 3 (`answer-v2` + tone only): the same | 19/21; 53.0, 42.8, 27.4 | the same | miss |

- `agent-v9` is served; the fast path keeps `answer-v2` (the rule fixed above),
  so §10's tone holds on the agent path only (Q14).
- Why the drafts missed: a friendlier model volunteers points and suspension
  with extra clauses, and says "bạn không bị phạt" where no provision says so.
- Causes found and fixed on the way: `finish.text`'s description asked for
  every amount with its citation, against the prompt; model-written years in
  names; an old amount rejected although its row was given.
- An independent review of the diff (tt-reviewer, another model) found five
  defects, each confirmed and fixed with a test: names shifted onto wrong rows;
  "mức áp dụng trước ngày …" rejected; a change claim with the wrong direction,
  the wrong date or no rows accepted; joined ranges in "nghìn" / "triệu"
  accepted; two periods of one provision sharing a source card. C and F were
  measured again after the fixes: same numbers.
- Official report of the committed state, all 251 dev questions:
  `eval/reports/A41-dev-20261225T162152Z` (clean tree, one repeat; fast path
  equal to the baseline).
- Open, not from this step: for a comparison without a date `resolve_date`
  returns today, so the model guesses the periods and can miss one (US-03 AC3).
  Suggested fix: let the tool return the span from the earliest corpus date for
  such a question, then run group C again. Before the deploy.
- Tone read by hand on 22 casual C and F answers: "bạn", the result first, no
  jokes, no swearing.

#### 8b result: comparisons without a date, 2026-12-26

- Cause: `/api/ask` knew the intent but did not pass it to the agent, whose
  `resolve_date` then said "today". 10 of 12 undated dev questions left a period
  out while fine accuracy read 27/27.
- First draft (all six change days in the prompt): 5 of 12 fell back, out of
  steps. Second (each decree's first day, amended versions added by code, one
  reminder): no fallback, but C028 filled 2016 with a railway offence; the match
  score check stops that (right rows ≥ 0.94, that one 0.46).
- Independent review (tt-reviewer, another model): 8 findings. Fixed with tests:
  numbers backed by a version the model never saw, prose an added version
  contradicts, an inverted gap, an accepted answer lost after the reminder, a
  dated question widened. Not changed: added rows may pass the limit of 10
  (stated in code); `/api/agent` has no router, so it keeps today; "năm 2017
  khác gì hiện nay" still reads as 2017 only (`question_period`, older than this
  step).
- The red-light question that showed the gap now lists all four periods, but its
  prose said the fine rose "một lần" before 2025 (it rose twice): a count of
  changes, which the prompt forbids, is now sent back too. No group C answer of
  the report holds one, so its numbers stand.
- Numbers: `docs/results.md`, "Comparisons without a date".

#### 7d–7i result, 2026-12-25

- Fixtures: three real answers with their events (`web/src/fixtures/`:
  `agent-several`, `agent-comparison`, `fast-vehicles`), recorded in-process
  through the app; edited copies are made in the tests and say so.
- Screenshots against the mock-ups found four defects no test saw: a second
  ring inside the question box, chips of a shortened citation list on the wrong
  bullet, half-bold ranges, a new answer hidden below the fold. Fixed.
- A second tt-reviewer pass (nine findings, no blocker left): fixed the period
  list without vehicle names, a fast table that dropped conditions, change
  claims on a day the fine did not change, true "no change" answers rejected,
  two tabs overwriting the history, two smaller ones on focus and a running
  ask; parked Q15. The 251 dev questions replayed on the final guard: no answer
  changed.
- Not caught by the guard: a change claim over two different behaviors of one
  vehicle type, and a model name that swaps two rows.

#### Handoff, 2026-12-25 (done, kept for reference)

Done: 7a (e9fde8b), 7b (5234a1b). **7c is in progress and uncommitted**:
`agent/{guard,loop,prompts,tools}.py`, `generation/prompts.py` and their tests.
Nothing is pushed. No web component has changed yet; the web types are current.

What 7c holds now:

- Prompts `agent-v9` and `answer-v3` with a shared `TONE`. v5–v8 are taken.
- `finish.names`: a short name per row from the model (label only; dropped when
  blank, over 60 characters or holding an amount) → `rows[].name`, else null
  and the UI falls back to `behavior_text`. Reason: real behavior texts run to
  five lines, so the approved table needs short names. SPEC §9 / §10 must
  still say this ("name" is the model's, every value is the record's).
- With two or more rows the prose carries no legal citation. `check_finish`
  checks it against all rows, `with_row_lines` writes the cited lines into
  `answer`. Reason: v9's first draft wrote shared citations ("điểm d khoản 9
  và điểm k khoản 1 Điều 7") the parser cannot read → rejected → fallback
  (F002, F027).
- `_range_problems`: "từ X đến Y đồng" must be one row's range or the total.
  Reason: C035 joined 3–5 and 4–6 million of two periods into "3 to 6".

Last full check, before the final one-line test fix: ruff and mypy clean, 1,748
tests passed, 1 failed (`test_finish_returns_args_as_data`, expected `names`);
that file was rerun alone after the fix. Rerun everything before the commit.

Next, in order:

1. The second smoke run finished (12 dev questions, 0.20 USD for the agent
   part): F 5/5 as the baseline and no fallback (F002, F027 fixed); C035 is
   right; A 3/3 on fines. To fix before the full run:
   - C028 0.0 (baseline 1.0). The prose gives the current period first and the
     older one as "trước đây" without dates; suspected cause, not checked:
     the scorer wants reverse-order older periods dated (SPEC v0.16).
   - All four C answers still state every period with its citation in the
     prose, so the list would repeat it and no row line is added to `answer`.
     The "only the current amount" rule of the prompt is not followed.
   - A081 has citation precision and recall 0.0 (repeat 0 of the baseline: see
     `show.py`); it cites the right fine. Look at how the text was parsed.
   Compare again with `PYTHONUTF8=1 python .../scratchpad/show.py s <ids>`. Reports, logs and
   caches are in the session scratchpad
   `C:/Users/Lenovo/AppData/Local/Temp/claude/s/038972307416/scratchpad/`
   (may be cleared; then run it again, under 0.5 USD). Scripts are kept in
   `.tientien/state/step7/` (not committed): `part.py` runs a set of ids with
   its own cache copy, so parts can run side by side; `show.py` compares them
   with the baseline; `replay.py` prints why a finish was rejected; `par.sh`
   runs the checks of `check.sh` in parallel. `part.py` and `show.py` read and
   write beside themselves.
2. Full dev gate: all 251 v3 dev questions, in 3 parts, against
   `eval/reports/A41-dev-20261225T065810Z` (agent-v4 / answer-v2, 3 repeats;
   it covers the agent and the fast path). Limits are in 7c above. Never test.
3. Read casual and polite questions by hand for tone, then commit 7c and write
   the note in `docs/results.md`.
4. 7d onward. Decided for 7f: replace the citation words that equal
   `citations[].path` in the prose with the `[n]` chip; in fast answers show a
   table only when the backed records differ in vehicle type, else the bullets
   of the text as a list.

`eval/reports/A41-dev-20261225T150705Z` is the first smoke run (11 questions,
draft prompt, dirty tree); it is not evidence for the gate.

### Step 8a: agent asks in the daily cap (Q12 A, SPEC v0.34)

- `admit` runs before the intent is known, so every ask takes 1 unit there;
  when the agent starts, 3 more are taken. `take_ask` gains a `units`
  argument.
- An ask already admitted is never refused for the 3 extra units. The day can
  end at most 3 units over the cap per agent ask running at once (4 slots:
  12 units, about 0.08 USD).
- An ask sent to the fast path because the agent is off or warming up takes
  1 unit. An agent run that falls back has spent its tokens and takes 4.
- Tests: units per route on `/api/ask` and `/api/agent`, per-IP count still 1,
  Postgres and in-memory counters.

## Risks And Recovery

- Step 0 below 95% → fix tools (most likely gaps in violation extraction)
  before step 4; if extraction gaps are large, park and ask whether to extend
  M5 extraction inside M9a.
- Agent does not beat `/api/ask` on group F → report the measured result;
  inspect traces before changing prompts; no test-set tuning.
- 30k tokens too small: every LLM call resends the system prompt, the six
  tool schemas and all earlier results, so 6–8 calls may pass 30k → the
  step 4f smoke run measures it; a change of budget is the user's (SPEC
  §17.4).
- Router misroutes → tune the intent prompt on dev; fallback keeps answers
  available.
- Public `/mcp` abused → disable the route by config; the API keeps working.
- Recovery: all work on `feat/m9a-agent-mcp`; `/api/ask` behavior for
  non-routed intents is unchanged, so reverting the router restores v0.20
  behavior.

## Progress

- [x] Step 0: spec (§17), SPEC v0.21, plan, decision 0005.
- [x] Step 1: benchmark v3 group F (80 questions reviewed).
- [x] Step 2: tool layer + step 0 sufficiency ≥ 95% (66/67, 98.5%).
- [x] Step 3: MCP server + contract and security tests (106 + 11 tests,
  demo recorded).
- [x] Step 4: agent loop + fault-injection suite (90 + 20 tests, smoke 8/10).
- [x] Step 5: router, `/api/agent`, SSE events (68 acceptance tests,
  router 97.2% on dev, API smoke 5/5).
- [x] Step 6: eval runs and results (A41 chosen; fallback target missed).
- [x] Step 7: UI redesign, agent view, e2e (7a–7i done 2026-12-25; Q13,
  Q14 and Q15 answered and applied 2026-12-26, SPEC v0.36).
- [x] Step 8: daily units (8a; its Postgres tests pass, 2026-12-27), the no-date
  comparison gap (8b), deploy with the agent on, HF v3, README, PR #38
  (2026-12-27).

## Decisions

- 2026-12-27 (auto): record vectors ship as a data-only image
  (`models/match.Dockerfile`, tag `match-v1` of the models package), pinned by
  digest like the models; without them each cold start encodes 2,303 records.
- 2026-12-27 (auto): a routed question answered while the agent warms up gets the
  §17.6 note; with the agent switched off it does not.
- 2026-12-27 (user): reload the production corpus, then turn the agent on.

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

- 2026-12-24: After a survey of comparable repos and eval guidance
  (kelvin2250/Agentic-RAG-Traffic-Law, meowwkhoa agentic RAG, OpenCaseLaw MCP,
  Anthropic tool and eval posts, τ-bench, agentevals, BFCL), the user approved
  SPEC v0.23: `lookup_violation` takes 1–4 behaviors and `response_format`;
  step 0 on all C and F dev with oracle pick, ranking and negatives beside it;
  evidence recall instead of path matching, steps and tool errors, pass^3 on
  dev, failure classes (§11.6); agent vs `/api/ask` by paired difference CI
  (§17.7). Reason: path grading is brittle, a top-1 pick mixes ranking with
  coverage, and with 40 test questions non-overlapping CIs need a gap of
  about 30 points.

- 2026-12-24 (auto): `Pipeline.rank` added beside `answer()` instead of
  extracting the ranking out of it — the fast path stays byte-for-byte the
  same code, so no v2 rerun is needed; cost: two copies of the filter and
  rerank steps (same helpers).
- 2026-12-24 (auto): step 0 runs on int8 ONNX models (the served
  configuration), offline history from the consolidated JSON.
- 2026-12-24 (auto): MCP on the SDK's low-level `Server`, not `MCPServer`
  decorators — schemas come from the existing Pydantic args models and calls
  go through `call()`, one source for bounds and hints (commits: 861f335).
- 2026-12-24 (auto): `/mcp` is a `Route` on the API app, not `Mount("/")` —
  a root mount would catch every unknown path and count it against the MCP
  limit (861f335).
- 2026-12-24 (auto): `/mcp` loads its context in a background thread and
  answers "warming up" until ready, instead of blocking startup — record
  matching encodes 2,303 behaviors (≈ 865 s without the cache) and `/api/*`
  must stay up (8b7c867).
- 2026-12-24 (auto): `verify_answer` checks at most 30 citations against
  history per call; more → ok false with a "not checked" problem (8b7c867).
- 2026-12-24 (auto): with ≥ 2 result_ids, `verify_answer` also accepts the
  fine sums and total points `compute_total_fine` gives for exactly those
  ids — still stateless, and the amounts stay code-computed (§17.3 AC2);
  without it the documented flow always failed (956730a).
- 2026-12-24 (auto): `/api/agent` takes exactly one user message in M9a —
  client-written assistant turns could plant tool results; M9b widens it
  (00acc3a).
- 2026-12-24 (auto): answer schemas moved to `api/answers.py` and the
  agent path to `api/agent.py`, re-exported from `main.py` — `main.py` was
  772 lines (00acc3a).
- 2026-12-24 (auto): agent off unless `AZURE_OPENAI_AGENT_DEPLOYMENT` is
  set; `LUATGT_AGENT=0` turns it off — routed questions then take the fast
  path with `fallback_reason` `disabled` (00acc3a).
- 2026-12-24 (agreed stop rule, Q10 A): agent back to agent-v4 without
  `compare_periods`; the tool stays on MCP (commit after e542bd3).
- 2026-12-24 (auto): agent-v5 (per-period `lookup_violation` spelled
  out) not kept; agent-v4 stays — 3 repeats on dev C show no accuracy
  gain and a lower pass^3 (0.70 vs 0.81); reports committed as a negative
  result.
- 2026-12-24 (auto): router prompt tuned once on dev (0.940 → 0.972) and
  stopped there; the 7 misses left are ambiguous "A hoặc B" wordings
  (200d741).

## Needs your input

- [x] Q16 (step 8b, 2026-12-26): SPEC §17.3 says each fine in `finish` references
  a `result_id` from an earlier tool call, and lists `question` and
  `default_today` as the sources of `resolve_date`. For a comparison over time
  the code now also (1) returns `default_corpus_range` with `period_starts` when
  the question has no date, (2) adds the other versions of an accepted row's
  provision, only when the act is worded the same, (3) sends back a row whose
  match score is below 0.5, and (4) asks once about a period no row covers. The
  added rows come from the records, never from the model. A: write this into
  §17.3 (recommended). B: remove (2) and let the model look each version up,
  which costs steps and brought missing periods back in dev. Needed before the
  PR; nothing else waits.
  Open-source survey (2026-12-26, code read at the commit given; none of them
  measures these choices, so this shows practice, not proof):
  - (1) and (2), history from code: `openfisca-core` 294e986
    (`openfisca_web_api/loader/parameters.py`) returns every dated value of a
    parameter; `korean-law-mcp` 71afbf6 (`src/tools/article-history.ts`) reads
    all versions of an article, up to 500 law versions, and warns that after a
    full rewrite the same article number may be another article. Our
    same-provision, same-wording condition covers that risk.
  - (2) after `finish`: `guardrails` 06d0ff2 names this pattern `fix_reask`
    (`types/on_fail.py`): code fixes, the check runs again, the model is asked
    only if it still fails. `with_versions` then `version_problems` is the same.
  - (3) score floor: `graphiti` 6a2a9da has `reranker_min_score`, default 0, set
    by the caller; `kl3inIT/traffic-law-chatbot` 7b6e2d0 (Vietnamese traffic
    law) defaults to 0.7 on embedding similarity, another scale. No value to
    copy; our 0.5 rests on 27 dev comparisons with one wrong row.
  - (4) one more round: `legal-rag-agent` (1040942669) 9944030 (`adaptive.py`)
    checks the evidence by rule and allows one follow-up retrieval.
  - Missing in ours: `korean-law-mcp` (`src/tools/chain-deadline.ts`) marks each
    part it had no time for, and `uk-legislation-mcp-server` e0106f8 returns a
    notice when the version differs from the date asked. Our agent can end with
    a gap and say nothing (C041).
  Option C (recommended now): A, plus (5): when an accepted comparison still has
  a gap, code appends one sentence naming the period the answer does not cover.
  It says "not covered by this answer", not "no fine existed".
  Answered 2026-12-26: C (SPEC v0.37). `with_uncovered` adds the sentence; on
  the saved dev group C answers it is added to 2 of 27 (C028, C041) and changes
  no score. Review: no false sentence found; a question on two far-apart years
  may name the years between; two acts in one question are not told apart.

- [x] Q1 (step 3, 2026-12-24): `verify_answer` arguments. A: answer text +
  the result ids and provision ids it relied on; the server rebuilds the
  context, stateless (recommended: same idea as `result_id`, checks amounts
  against the cited records). B: answer text only, citations checked against
  the whole corpus, amounts not checkable.
- [x] Q2 (step 3, 2026-12-24): when rerank is busy, §17.5 says 503. A: tool
  result `is_error=True`, "busy, retry in 5 s" (recommended: MCP reports tool
  failures inside the result so the model can retry; an HTTP 503 means the
  server is down to most clients); needs SPEC §17.5 wording changed. B: keep
  503: middleware takes a slot for every `/mcp` POST, including `tools/list`.
  Answered 2026-12-24: Q1 A, Q2 A (SPEC v0.24).
- [x] Q3 (step 5, 2026-12-24): SPEC §17.2 names two new intents,
  `multi_violation` and `comparison`, but `compare_over_time` already
  exists and means the same (group C, E11). A: route the existing
  `compare_over_time`, add only `multi_violation`; SPEC §17.2 and §9 say
  `compare_over_time` (recommended: one intent per meaning, E11's
  fallback path keeps working, §17.7's group C target needs C on the
  agent anyway). B: add `comparison` beside `compare_over_time` and let
  the prompt tell them apart (two labels for one meaning; the router
  number gets noisier).
- [x] Q4 (step 5, 2026-12-24): an agent ask costs about 4–6 LLM calls
  (smoke: ~14k prompt tokens a question on gpt-4.1-mini) against 1–2 on the
  fast path. A: count it as one ask in the per-IP and daily caps, revisit
  in step 6 once the model and cost per question are measured
  (recommended: on mini the daily cap of 100 stays near today's cost).
  B: count it as 3 asks now (safe if step 6 picks gpt-4.1, but a user hits
  the 20/day cap after 7 complex questions).
  Answered 2026-12-24 ("duyệt làm đi", the recommended options): Q3 A,
  Q4 A (SPEC v0.25).
- [x] Q5 (step 6, 2026-12-24): group F questions share clauses, so
  per-question resampling (§11.4 today) can make the CI too narrow. A:
  resample clusters (questions grouped by shared gold provision) for the
  F and C comparisons, report the per-question CI beside it (recommended:
  Miller 2024; ~20 lines in `ci.py`; the verdict uses the cluster CI).
  B: keep per-question resampling as §11.4 says.
- [x] Q6 (step 6, 2026-12-24): §11.4 runs test once per configuration.
  A: keep one run (recommended: repeats on test drift toward test
  tuning; consistency is measured on dev by pass^3). B: 3 runs on test and
  average per question (less noise, 3× test cost).
  Answered 2026-12-24 ("làm như bạn đề xuất đi"): Q5 A, Q6 A (SPEC v0.26).
- [x] Q7 (step 6b, 2026-12-24): how is "total fine correct" read from
  each path? The agent returns a structured `total`; `/api/ask` (E12)
  returns text only, and no eval code reads a total from text (`score`
  grades fine accuracy for A–C only). A: one deterministic parser reads
  the total (min, max, points) from the answer text of both paths, the
  text the user sees; the agent's structured `total` is reported beside
  as a diagnostic (recommended: same rule for both sides of the headline
  comparison; a parser with its own unit tests, as §11.4 already asks for
  fine amounts). B: agent by structured `total`, E12 by the text parser
  (two rules on the two sides of one comparison). C: agent by structured
  `total`, E12 scored 0 on F because it never states a total (the
  difference is then decided by definition, not measured).
  Answered 2026-12-24 ("làm như bạn đề xuất đi"): A (SPEC v0.27).
- [x] Q8 (step 6c, 2026-12-24): the 30k token budget (§17.4) sums the
  prompt tokens of every call, and each call resends the whole history, so
  5 calls of ~5k each spend it; 60–80% of those tokens are cached (a
  quarter of the price). Dev C+F, AMINI, agent-v4
  (`AMINI-dev-20261224T144433Z`): 10 of 67 fall back on `tokens`, fallback
  rate 21% against the §17.7 target of 5%; C 0.89, F 0.775. Running the
  matrix now buys a known ~20% of fallbacks. A: count the budget on
  uncached prompt tokens plus completion tokens, same 30k (recommended:
  the budget then tracks cost and latency, which is what it guards; when
  the 10 stopped, none had used more than 10.2k uncached plus completion
  tokens, though a run that goes on spends more; the 45 s time budget and
  8 tool steps still cap a runaway loop). B: raise the
  budget to 45k counted as today. C: keep 30k as today and report the
  fallback rate as measured.
  Answered 2026-12-24 ("làm theo đề xuất của bạn đi", after an open-source
  survey: step and turn limits everywhere, cost budgets in SWE-agent,
  OpenHands, mini-swe-agent, observation masking for long loops): A
  (SPEC v0.29).
- [x] Q9 (step 6c, 2026-12-24): the 8-step budget (§17.4) is too small
  for group C. Dev C, AMINI, agent-v4, 3 repeats: 60 of 81 runs end at 8
  tool steps; 16 of 81 fall back (target 5%), 14 of them a rejected
  finish with no step left to fix it. A compare question needs
  `resolve_date`, `get_provision` per version and `lookup_violation` per
  period, plus retries. A prompt fix (agent-v5) moved rejections to step
  fallbacks and did not raise accuracy. Options:
  A: a deterministic `compare_periods(behavior, vehicle_type)` tool that
  returns one `lookup_violation` result per period of the provision's
  timeline (recommended: agent.md already plans it as an ablation "if
  group C shows missed periods"; one call replaces 3–5, cost and latency
  go down, the guard stays as is; needs tests, MCP schema, SPEC §17.3
  row). B: raise the step budget for `compare_over_time` to 12, SPEC
  §17.4 (smallest change; more calls, higher cost and p95 latency; the
  model may still skip the per-period lookup). C: keep 8 and report
  group C's fallback rate as measured.
  The matrix, the ablations and 6d wait on this answer.
  Answered 2026-12-24 ("làm như bạn đề xuất đi"): A (SPEC v0.30).
- [x] Q10 (step 6c-cp, 2026-12-24): with `compare_periods` the mini
  driver falls back far less on group C (5 vs 16 of 81, 6 vs 60 runs at
  8 steps, −24% cost) but answers worse (pass^3 0.67 vs 0.81; C mean
  0.78 vs 0.86); a second prompt fix made it worse (table in 6c-cp).
  A: the agent keeps agent-v4 and its tool list without
  `compare_periods`; MCP keeps the tool for external clients; group C's
  fallback rate (~20%) is reported as measured against the 5% target
  (recommended: accuracy is what the user sees, and a fallback still
  answers through the fast path; the tool's value for a stronger
  driver can be tested in the matrix). B: the agent uses agent-v6 with
  the tool (fallback target nearly met, cheaper, less accurate on C).
  C: keep tuning the v6 prompt on dev (two rounds failed; risk of
  fitting the 27 dev questions).
  The matrix and 6d wait on this answer.
  Answered 2026-12-24 ("team làm như đề xuất đi": one v8 try, else A):
  v8 missed the stop rule → A (SPEC v0.31).
- [x] Q11 (step 6c, 2026-12-25): answers to multi-violation questions often
  leave out the total points deducted, although the tool computed them (A41:
  43 of 51 wrong F answers have the right structured total). Fix it before
  6d? A: when a total exists, code adds a sentence with the total points
  from the structured total (recommended: no extra model call and no new
  rejections; the number comes from code, as §17.3 wants; then rerun dev
  group F for the three configs). B: the guard rejects a `finish` that
  omits the total points (the model writes it, but `rejected` is already the
  main fallback reason for AMINI and AHYB). C: leave it, freeze as is and
  report it (AMINI is then likely chosen, partly because gpt-4.1 leaves the
  points out). A and B change user-visible answers (SPEC §17).
  6d and 6e wait on this answer.
  Answered 2026-12-25 ("đồng ý, thêm câu tổng điểm trừ rồi chạy lại nhóm
  F"): A (SPEC v0.32).
- [x] Q12 (step 6f, 2026-12-25; revisits Q4): an A41 agent ask costs 0.0254 USD
  on test against 0.0057 for a fast one, about 4.4 times. The daily cap of
  100 asks for all clients was set for about 0.6 USD a day; with agent asks
  counted once the worst case is about 2.5 USD a day (76 USD a month; the
  targets are 5 for Azure OpenAI and 10 in total). A: an agent ask takes 4 of the 100 daily
  units, and still 1 of the 20 per IP (recommended: the worst case stays
  near 0.6 USD a day, and one user's limit does not change). B: keep
  counting once and rely on the budget alerts. C: serve AMINI instead (0.0066
  per agent ask), against the selection rule.
  Needed before step 8 (deploy); step 7 does not wait.
  Answered 2026-12-25 ("Q12 làm như bạn đề xuất"): A (SPEC v0.34, step 8a).
- [x] Q13 (step 7c, 2026-12-25): SPEC §9 / §10 do not say where a row's short
  name comes from. Real behavior texts run to five lines, so the approved
  table needs short names, and the code already sends a model-written
  `rows[].name` (label only: dropped when it holds an amount or a year, or when
  names and rows differ in number; null → the UI shows `behavior_text`). Every
  value stays the record's. A name that swaps two rows is not caught; the
  verbatim text is one click away on the row's source. A: add this to §9 and
  §10 (recommended). B: no names, always the full `behavior_text`.
  Needed before the PR; nothing else waits.
  **Answered 2026-12-26: A.** In SPEC §9 and §10.
- [x] Q14 (step 7c, 2026-12-25): SPEC §10 asks every answer to follow the
  user's tone, but the fast path keeps `answer-v2`, which has no tone rule:
  three drafts of `answer-v3` missed the dev gate (7c result). Its answers are
  neutral and polite; they do not turn casual. A: accept it and say so in §10
  (recommended: accuracy and refusals matter more than tone; the agent path
  follows the tone). B: tune further, e.g. a separate rewrite call, which adds
  cost and latency to every ask. Needed before the PR; nothing else waits.
  **Answered 2026-12-26: A.** In SPEC §10.
- [x] Q15 (step 7i, 2026-12-25): US-10 AC1 asks each row for its additional
  penalties; the approved table has fine, points and licence suspension only,
  so confiscation or a forced repair shows only when the prose says it. The
  records hold these as whole legal sentences (922 of 2,303 records), too long
  for a column. A: a line under the table, "Có hình thức phạt bổ sung khác,
  xem nguồn [n]", for rows that have them (recommended: nothing is hidden and
  the table stays short; needs one row field). B: narrow AC1 to fine, points
  and suspension. Needed before the PR.
  **Answered 2026-12-26: A**, with two changes found while building it.
  (1) The cited provision's text does not hold these sentences (they stand in
  other clauses), so the source panel now shows them verbatim under it. (2)
  The field also holds remedial measures (423 records have only those) and
  conditional ones, so the line reads "Có thể kèm hình thức phạt hoặc biện
  pháp khắc phục khác, xem nguồn [n]".

## Validation

- Focused proof: tool unit tests; step 0 sufficiency report; fault-injection
  suite; MCP contract and security tests.
- Integration or end-to-end proof: eval reports under `eval/reports/` for the
  §11.6 comparisons; Playwright e2e for the agent view; a recorded MCP client
  session.
- Repository-required checks: `bash scripts/check.sh`.

## Result

2026-12-27: merged, deployed, agent on in production, benchmark v3 public.

- Verified on v3 test: the agent gives the right total for 34 of 40
  multi-violation questions, the fast path for 6 (corrected counts). Checks: 1,832
  Python tests with the Postgres ones, 88 web tests, 17 e2e tests, CI green.
- Verified in production: the corpus was reloaded (2,295 to 2,303 violation
  records) and equals the local records on eight sampled dates; agent p95 19.1 s
  (n = 11), no fallback; per-stage split in `docs/results.md`.
- Limitations: test fallback rate 5.7% against the 5% target; no gain on group C;
  the served prompt `agent-v9` was measured on dev only; fast path p95 8.6 s on 7
  questions against 8 s.
- Not deployed: `/mcp` over HTTP. It needs the user's OK (§17.5) and the read-only
  role `luatgt_reader`; until then it answers 404.
- Follow-up: measure the M10 gate on more questions; remove two leftover
  `ClientIPAddress_2026-12-11` firewall rules on the production Postgres.
