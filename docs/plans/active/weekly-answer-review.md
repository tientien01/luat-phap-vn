# Execution Plan: recurring review of real asks

Date: 2026-12-28

## Status

Active. Step 1 is done. Next: step 2, the first review.

## Outcome

Every week (monthly at the least) the user reads a short, prepared list of real
asks. Each wrong answer found becomes an approved expected answer, a test and a
fix, so the same fault does not come back.

## Context

- Agreed on 2026-12-28 in the
  [realistic questions plan](../completed/realistic-questions.md), section
  "After this plan". The faults still open are in its Result.
- Traces: `trace_details` in `src/luatgt/api/main.py` tags refusals, low
  confidence and retries. Langfuse Cloud, free plan, keeps 30 days.
- Traces before 2026-12-28 include fakes from test runs. PR #41 stops new ones.

## Scope

In scope: choosing the asks to read, the review itself, turning a wrong answer
into a test and a fix, a notice to users that questions are stored.

Out of scope: a new library or service, cached corrected answers, learning
without approved answers (all rejected in the realistic questions plan), M10.

## Approach

1. **R30**, the first case, as a trial of the loop: wrong answer, test, fix,
   measure.
2. **First review by hand**, no new code. From the last 7 days of traces, read
   every flagged ask (thumbs down, refusal, low confidence, retried, agent
   fallback, slower than 20 s) and about 10 random others. Claude prepares the
   list with the official text beside each answer; the user decides right or
   wrong. This shows how many asks there are and which flags find real faults.
3. **Handle what it finds.** One fault, one failing test, one fix. Questions
   and answers of real users stay out of the public repo; a test uses a reworded
   question.
4. **Automate only what step 2 showed to be slow**: an annotation queue, then a
   Langfuse judge on a sample. Compare the judge with the user's verdicts before
   its flags are trusted.
5. **On a new decree or a changed prompt or model**, rerun the realistic
   questions and the old benchmark, and recheck the expected answers affected.

## Known dates

| Date | What | Action |
|---|---|---|
| 2027-07-01 | Motorbike emission inspection starts in Hanoi and Ho Chi Minh City (Decision 13/2026/QĐ-TTg) | Decide how to answer Art. 32(1)(b) of Decree 168/2024 before this day |
| 2028-07-01 | Same, other centrally run cities | |
| 2030-07-01 | Same, provinces, which may start earlier | |

The start depends on the place, and records hold only dates. One date for the
whole country would be wrong, so the point stays out of dated results for now.
Source: the government policy page of 2026-04-07 (xaydungchinhsach.chinhphu.vn);
the signed decision itself was not read.

## Risks And Recovery

- Few real asks: the review then says little. Read all of them.
- Real questions can hold personal data: keep them in Langfuse and in the
  untracked `eval/data/drafts-real/`, never in Git.
- Traces expire after 30 days, so a skipped month loses its asks.

## Progress

- [x] 1. R30 fixed. The earlier diagnosis was wrong: the agent's rejected answer
  did not leak. The fast path's fallback answer said "KHÔNG TÌM THẤY QUY ĐỊNH"
  after a false claim, and that wording excused it from citing a source. Now an
  answer that uses the wording and cites nothing is a refusal (`says_refusal`,
  `generation/verify.py`). Over 9,982 stored answers the rule changes 8, all
  uncited claims; answers that cite a clause for part of the question are kept.
  R30 is now refused, not answered: finding the right clause is still open.
- [ ] 2. First review.
- [ ] 3. Fixes from it.
- [ ] 4. Queue and judge, if step 2 shows the need.
- [ ] 5. Notice to users on the web app.

## Decisions

- 2026-12-28 (auto): the first review is done by hand before any tooling, to see
  which flags find real faults.

## Needs your input

- [ ] 2026-12-28: Tell web users that questions are stored? Options: (a) one line
  under the question box: "Câu hỏi được lưu 30 ngày để cải thiện chất lượng. Đừng
  nhập thông tin cá nhân."; (b) a separate privacy page. Recommend (a). Blocks:
  step 5.

## Validation

- Focused proof: a failing test first for each fault.
- Integration or end-to-end proof: the realistic questions, before and after.
- Repository-required checks: `bash scripts/check.sh`.

## Result

Complete after implementation.
