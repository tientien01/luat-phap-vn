# Agent & MCP

> Part of [SPEC](../../SPEC.md). Section numbers (§) are global across the spec.

## 17. Agent & MCP (M9a)

Decided in the M9 spec interview, 2026-12-17. Plan:
[m9a-agent-mcp](../plans/completed/m9a-agent-mcp.md). Loop design:
[decision 0005](../decisions/0005-custom-agent-loop.md).

### 17.1. Scope

The agent answers the questions the single-pass pipeline (§7.2) handles worst:

| Type | Example | In M9a |
|---|---|---|
| Multi-violation total | "Xe máy vượt đèn đỏ, không đội mũ, không mang bằng thì phạt tổng bao nhiêu?" | Yes (US-10) |
| Cross-period comparison | "Mức phạt nồng độ cồn ô tô thay đổi qua các nghị định thế nào?" | Yes (US-03, group C) |
| Multi-turn follow-up | "Vậy ô tô thì sao?" | No, M9b |
| Clarifying question | "Bạn đi loại xe nào?" | No, M9b |

Out of scope: aggravating or mitigating circumstances, repeat offences, and the
"usual fine" within a range (answers keep the min–max range; backlog, §15 Q5).
The agent takes a `messages` list, not a single question, so M9b adds history
without rewriting the loop.

### 17.2. Routing

- `/api/ask` stays the fast path. Query understanding (§7.2 step 1) gains the
  intent `multi_violation`; questions with it or with the existing
  `compare_over_time` intent go to the agent, all others stay on the fast path. No extra LLM call.
- `POST /api/agent` runs the agent directly, for eval and debugging (§9).
- Router accuracy is measured (§11.6).

### 17.3. Tools

Every tool validates its arguments with Pydantic and returns one envelope:
`{ result_id, status: "ok" | "not_found" | "error", data, provenance }`, where
`provenance` lists document, Article/Clause/Point path, `valid_from`, `valid_to`
and source URL. `not_found` is explicit; a tool never returns a near miss as a
hit.

| Tool | Input | Output | Built on |
|---|---|---|---|
| `resolve_date` | question text | date or period, source (`question`, `default_today`, or `default_corpus_range` with `period_starts`, see Comparisons over time), `in_corpus_range` | `retrieval/temporal.py` |
| `search_provisions` | query, as_of or period, vehicle_type?, limit ≤ 20 | ranked provisions with rerank scores | hybrid + temporal filter + rerank |
| `lookup_violation` | 1–4 behavior texts, vehicle_type?, as_of, response_format? (`concise` \| `detailed`) | per behavior text: candidate violation records with match scores (fine min/max, suspension, points, readable citation) | `Store.violations` + dense/rerank match on behavior text |
| `get_provision` | citation or provision_id, as_of | version text valid at as_of, plus its timeline (every version with validity interval) | `PgStore.history` |
| `compute_total_fine` | list of `result_id`s from `lookup_violation` | total min, total max, total points, additional penalties (suspension, confiscation) | new; pure code, no LLM |
| `compare_periods` | 1 behavior text, vehicle_type?, date_from?, date_to? (default: corpus start to today), scope? (`all` \| `previous`: today's period and the latest earlier one with a different first candidate), limit ≤ 5 (default 2) | the periods between the validity boundaries of the matching records, each with its candidate violation records (as `lookup_violation`, concise, plus a code-written `period_text`, e.g. "từ 01/01/2020 đến 31/12/2024"); adjacent periods with the same candidates merged | `Store.violations` + the same match; pure code, no LLM |
| `finish` | `type: answer \| refusal`, text, per-violation rows, citations | ends the loop | new |

Rules:
- Each fine, point or month in `finish` must reference a `result_id` from an
  earlier tool call; an unreferenced number is rejected and the agent retries.
- `compute_total_fine` applies the multiple-violation rules confirmed from the
  corpus (2026-12-23): each violation is fined separately and the fines are
  added, so total min and total max are the sums (Law 15/2012 Art. 3(1)(d) as
  amended by Law 67/2020; Decree 168/2024 Art. 5(2); Decree 100/2019 Art.
  81(2)). Total points, from 2025-01-01: only the violation with the most
  points is deducted (Decree 168/2024 Art. 50(1)(b)), and none when any
  violation also suspends the licence, since only the suspension applies
  (Art. 5(2)). Before 2025-01-01 there are no points (null). The step 2 legal
  check re-confirms these against Law 88/2025.
- No points are deducted when one of the violations is driving without a
  licence: there is no valid licence to deduct from, so total points are 0
  (user decision 2026-12-28).
- Some Clauses fine "vi phạm quy định tại điểm ... khoản ... Điều này mà gây
  tai nạn giao thông" (e.g. Decree 168/2024 Art. 7(10)(b)). When an act such a
  Clause lists caused an accident, that Clause replaces the act's own fine and
  points; the two are never added. `lookup_violation` returns the Clause with
  the act as `if_accident`, and `compute_total_fine` rejects both together
  (user decision 2026-12-28).
- An answer that states the computed total fine of two or more violations also
  states the total points when `compute_total_fine` gives more than 0. When
  no sentence about the total states exactly those points, code appends one
  from the computed value, after `finish` has passed its checks (Q11 A,
  2026-12-25). An answer that gives no total fine (a violation without a
  match, or alternatives) gets no total points either (US-10 AC3).
- A vehicle type left unspecified keeps US-01 AC2: list every vehicle type.
- `compare_periods` is an MCP tool only (Q10 A, 2026-12-24). The agent
  reads the timeline from `get_provision` and calls `lookup_violation` per
  period (agent-v4). With the tool in its list, the gpt-4.1-mini agent fell
  back less on dev C (6 vs 16 of 81 runs) but answered worse (C 0.77 vs
  0.86, pass^3 0.63 vs 0.81, even with code-picked periods and
  code-written dates), so the agent keeps the step-budget fallbacks, which
  the fast path still answers. Its `result_id`s count as `lookup_violation`
  ones for `verify_answer` and `compute_total_fine`. A window partly outside the data is clamped to it; wholly
  outside is `not_found`. At most 12 periods per call (the latest kept,
  `truncated: true`); on MCP it takes a busy slot like `lookup_violation`.

Comparisons over time (US-03), when the router reads that intent and the user
picked no date (Q16, 2026-12-26). Agent path only; the MCP tools do not change.
All but the first rule need a range longer than one day:
- **Range.** A question without a date gets the whole corpus (US-03 AC3):
  `resolve_date` returns source `default_corpus_range` and `period_starts`, the
  first day of each decree.
- **Versions added by code.** After `finish` passes its checks, code adds the
  other versions of each row's provision in the range, only when the act is
  worded the same and the vehicle type is the same. These rows come from the
  structured records, never from the model, so they need no earlier tool call.
  When the answer's text contradicts them, `finish` is sent back with the rows
  shown.
- **Rows that are not the act.** A row whose `lookup_violation` match score is
  below 0.5 is sent back. The value rests on 27 dev comparisons: right rows
  scored 0.94 or more, the one wrong row 0.46. The message also says what to
  do about that period, so it replaces the reminder below.
- **Periods left out.** When the rows leave part of the range uncovered, the
  agent is asked once to look it up, if two steps are left. If a period is
  still uncovered in the final answer, code appends one sentence that names it
  (and the vehicle type, when only some are affected). It says the answer does
  not cover the period, not that no fine existed. An answer without fine rows
  gets no such sentence. Coverage is checked per vehicle type, not per act:
  with two acts in one question, a period only one of them covers is not seen.

Mandatory verification after `finish` (not a tool the agent may skip), reusing
`generation/verify.py`: every citation exists and is valid at its date, and
every amount appears verbatim in the cited provision text.

Step 0 (tool sufficiency): before the loop is built, scripted ideal tool
sequences on every dev question of groups C and F must reach the gold answer
on **≥ 95%**. The script picks the gold record when it is among the returned
candidates (oracle pick), so the gate measures what the tools can reach, not
how they rank; ranking is reported beside it per behavior (Hit@1, Recall@5,
MRR), with false-premise questions of group E dev as negatives. Below the
gate, fix the tools first. This is the ceiling of the agent.

### 17.4. Agent loop

- Own loop, no framework (decision 0005): an explicit state machine
  plan → call tool → observe → … → `finish` → verify → respond, or fallback.
- `ChatModel` (`src/luatgt/llm`) gains tool calling in the OpenAI schema, so
  any OpenAI-compatible server (Azure, vLLM) can drive the loop.
- Budget per question: **8 tool steps, 30k tokens, 45 s**. Tokens count what
  is billed in full: uncached prompt tokens plus completion tokens; prompt
  tokens served from the prompt cache are not counted (each call resends the
  history, mostly cached; a cost-style budget as in SWE-agent and OpenHands).
- Retries: the openai client retry plus backoff on 429 and timeout.
- **Fallback:** budget exceeded, or the LLM still failing after retries →
  answer from the fast path, with a note that the question was complex and the
  answer may be incomplete. A partial total is never returned.
- Each loop step is a tracing span.
- Model: chosen by eval among gpt-4.1, gpt-4.1-mini and a hybrid (mini drives
  the loop, 4.1 writes `finish`), by the selection rule of §11.4. Chosen on v3
  test, 2026-12-25: **gpt-4.1** for both; neither cheaper configuration
  cleared the margin ([results](../results.md)).

### 17.5. MCP server

- Official MCP Python SDK. Transports: stdio (local) and Streamable HTTP at
  `/mcp` on the Azure API app, public, read-only, no auth (public legal data,
  as OpenCaseLaw does).
- Tools: `resolve_date`, `search_provisions`, `lookup_violation`,
  `compare_periods`, `get_provision`, `compute_total_fine`, and `verify_answer` (citation and
  verbatim-amount check that external clients call themselves). `finish` is
  not exposed.
- `verify_answer` takes the answer text plus the `result_id`s and provision
  ids it relied on and an `as_of`; the server rebuilds that context from the
  ids (stateless, like `result_id`) and checks citations and amounts against
  it. An id that does not resolve is reported as a problem, never guessed.
- Every tool declares an `outputSchema` and returns `structuredContent`; the
  server `instructions` tell clients to cite only tool results and to call
  `verify_answer` before answering.
- Protection (OWASP MCP cheat sheet): a read-only Postgres role; `Origin`
  check (invalid → 403, missing → allowed); per-IP rate limit (30 requests per
  minute); bounded arguments (`limit ≤ 20`, query length); rerank shares the
  existing semaphore; when it is busy the tool returns an error result
  (`isError`) with a retry hint, so the client's model can retry (an HTTP 503
  reads as a server outage to most MCP clients).
- Deploying `/mcp` publicly needs the user's OK at that step.

### 17.6. UI (agent path)

- While the agent runs, one line that changes in place with the current tool
  call ("Đang tra lỗi …"). After it, a small line "Đã tra cứu n bước trong t
  giây" that opens the list of steps; the list ends with "Đối chiếu câu trả
  lời với n căn cứ" for an accepted agent answer with citations.
- A visually hidden `role="status"` region, present from first render,
  announces events only ("Đang tra 3 vi phạm", "Đã có câu trả lời"); focus
  stays in the question box; each answer has a heading.
- Answer: the layout of §10. Several violations: a table with one row each
  (behavior, fine, points, citation) plus a total row; no total when one
  violation has no match, and a line under it when a row has other sanctions
  (§10). A comparison: one list line per period.
- Each row carries its citation number, which opens the citation panel.
- Fallback answers show the fast-path answer with a one-line note.
- No "agent" badge and no verification badge: an answer that fails
  verification is never shown, so a badge would say nothing.

### 17.7. Targets and done criteria

Measured on the test split (§11.6):

| Metric | Target |
|---|---|
| Total fine correct (min, max, points), v3 test | Agent > `/api/ask`: paired bootstrap 95% CI of the difference above 0 (§11.4) |
| Fine accuracy, group C | Not worse than E11 (paired difference CI contains 0 or is positive) |
| Invalid citations on agent answers | 0 |
| Whole system on v2 (316) | No regression vs E12 in any group |
| Router accuracy | ≥ 95% |
| Fallback rate | ≤ 5% |
| Agent path p95 latency | ≤ 30 s |
| Fault-injection tests | 100% pass |

A negative result is reported as measured.

### 17.8. M9b preview (not specified yet)

Multi-turn follow-ups (client sends history, server stays stateless; changes
§10 "answered independently") and clarifying questions (`ask_user`; changes
US-01 AC2 for the cases that ask). Optional ablation: a decision model such as
JEV vs the LLM intent for "ask back or not". Specified after M9a results.
