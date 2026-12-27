# User Stories

> Part of [SPEC](../../SPEC.md). Section numbers (§) are global across the spec.

## 2. User Stories & Acceptance Criteria

Priority: **Must** (v1 release blocker) · **Should** (v1 if time allows) · **Could** (stretch).
Each story lists how it is verified (eval group, §11; or test type).

### US-01 (Must) — Current fine lookup
As a **driver**, I want to know the current penalty for a behavior, so that I understand the consequences before or after a violation.
- **AC1** Given "xe máy vượt đèn đỏ phạt bao nhiêu?" with no date, when I ask, then `as_of_used` = today and the answer shows fine range, additional penalties, and points deducted, each with a citation to a provision valid today.
- **AC2** Given a question with **no vehicle type**, then the answer lists the penalty for **every vehicle type** that has a matching provision (one table row per type), instead of asking back.
- **AC3** Given a behavior matching several points (e.g. with vs without causing an accident), then all matching variants are listed with their conditions.
- **AC4** Every number shown (VND, months, points) equals the structured record of the cited provision.
- Verified by: group A; Fine Accuracy, Citation P/R.

### US-02 (Must) — Point-in-time fine lookup
As a **person cited in the past**, I want the penalty that applied on my violation date, so that I know what actually applies to me.
- **AC1** Given "ô tô vượt đèn đỏ tháng 3/2021", then `as_of_used` falls in 2021-03 and all citations come only from provisions valid at `as_of_used`.
- **AC2** Given a relative or vague date ("năm ngoái", "hồi Tết"), then the answer text names the resolved date; asking again with another date re-runs the query for that date.
- **AC3** Given current rules are lighter than at `as_of_used`, then the more-favorable-law note (§4.4) is shown.
- **AC4** Given `as_of` earlier than the earliest corpus date, or in the future, then the system says the date is outside the supported range and cites nothing.
- Verified by: group B; Fine Accuracy, Temporal Precision.

### US-03 (Should) — Change over time
As a **curious user**, I want to see how a penalty changed across periods, so that I understand the trend.
- **AC1** Given "mức phạt vượt đèn đỏ xe máy thay đổi thế nào từ 2016?", then a timeline lists each period (document, validity interval, fine range) in chronological order, with no gaps or overlaps.
- **AC2** Periods with unchanged penalties are merged or marked "unchanged".
- **AC3** Given a comparison with no date ("mức phạt hiện nay và trước đây thay đổi thế nào?"), then the periods run from the earliest corpus date to today (E11; user decision 2026-12-08).
- Verified by: group C; Fine Accuracy per period, Temporal Precision.

### US-04 (Must) — Rules and license points
As a **driver**, I want answers about traffic rules and license point deduction/restoration, so that I understand obligations beyond fines.
- **AC1** Given a rule question ("bằng lái bị trừ hết điểm thì sao?"), then the answer cites the relevant law/decree provisions valid at `as_of_used`.
- **AC2** Answers never state a number or condition that is not in the cited provisions (faithfulness).
- Verified by: group D; Citation P/R, Faithfulness.

### US-05 (Must) — Refusal
As **any user**, I want the system to say when it does not know, so that I am not misled.
- **AC1** Given an off-domain question ("thủ tục ly hôn?"), then the system refuses politely and suggests the supported scope.
- **AC2** Given an in-domain false premise (a behavior with no provision), then the system answers "no matching provision found" and invents no penalty.
- **AC3** No citation is shown with a refusal.
- Verified by: group E; Refusal P/R.

### US-06 (Must) — Verifiable citations
As **any user**, I want to open the exact legal text behind each claim, so that I can check it myself.
- **AC1** Each citation `[n]` opens a panel with the verbatim provision text, document title, Article/Clause/Point path, and validity interval.
- **AC2** Citations that fail verification (§7.2 step 6) are never shown as verified; the answer is flagged "low confidence".
- **AC3** A disclaimer ("for reference only, not legal advice") is always visible.
- Verified by: Citation Precision; Playwright E2E test.

### US-07 (Should) — Feedback
As **any user**, I want to rate an answer, so that the maintainer can find failures.
- **AC1** 👍/👎 with optional comment is stored with the `trace_id` and visible in Langfuse.
- Verified by: API test.

### US-08 (Should) — Cold start transparency
As **any user**, I want to know the server is waking up, so that I do not think the app is broken.
- **AC1** When `/api/health` does not respond within 3 s, the UI shows a "waking up the server…" state until it responds or 60 s pass, then shows a retry option.
- Verified by: manual test after scale-to-zero; cold start target (§1.5).

### US-09 (Could, stretch; dropped, decision 0002) — Rule + penalty in one answer
As a **driver**, I want both the rule and the penalty for breaking it, so that I get a complete answer.
- **AC1** Given a question that needs both, the answer has a **Rule** section [law citation] and a **Penalty** section [decree citation], both valid at `as_of_used`, using only verified links (§5.5).
- Verified by: group D dual-citation subset; ablation E4b.

### US-10 (Must, M9a) — Total fine for several violations
As a **driver stopped for several violations at once**, I want the total penalty, so that I know what I face overall.
- **AC1** Given a question naming 2–4 violations (and optionally a vehicle type and date), then the answer has one row per violation (fine range, points, licence suspension, citation; other sanctions as a line under the table that points to the row's source, §10) and a total row (sum of minimums, sum of maximums, total points by the multiple-violation rules of §17.3), all valid at `as_of_used`.
- **AC2** Every amount is computed by code from structured records, and every row links to its citation; no amount comes from the LLM alone (§17.3).
- **AC3** If any violation has no matching provision, the answer says so for that row and gives no total, instead of a partial total.
- **AC4** If the agent exceeds its budget or the LLM fails, the fast-path answer is shown with a note that it may be incomplete (§17.4).
- Verified by: group F (§11.6); total fine accuracy, citation precision; fault-injection tests.

### US-11 (Should, M9a) — Use the tools from my own assistant
As a **developer or legal-tech user**, I want to call the lookup tools from an MCP client (e.g. Claude Desktop), so that my assistant answers with dated, cited traffic-law data.
- **AC1** The MCP server lists `resolve_date`, `search_provisions`, `lookup_violation`, `get_provision`, `compute_total_fine`, `verify_answer`, each with input and output schemas (§17.5).
- **AC2** Results carry provenance (document, path, validity interval); a miss returns `not_found`, never a near match.
- **AC3** The public endpoint is read-only, rejects an invalid `Origin` with 403 and rate-limits per IP.
- Verified by: MCP contract tests; security tests; a recorded demo session.
