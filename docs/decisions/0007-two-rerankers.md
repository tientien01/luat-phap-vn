# 0007 A small reranker for the fast path, bge for the agent

Date: 2027-01-02

## Status

Accepted by the user.

## Context

Rerank takes a third of a fast-path answer (2.19 s of about 6.5 s on Azure). M10 tested
two small models for the whole system. By the rule fixed before the test run neither may
replace `bge-reranker-v2-m3`: the 40 questions that ask for a total (group F, answered
by the agent) do not prove them non-inferior. Every other check passed
([results](../results.md), "Smaller reranker").

## Decision

- `/api/ask`'s fast path reranks with `lupe-multilingual-reranker-small` (int8, refusal
  below 0.9).
- The agent and `/mcp` keep `bge-reranker-v2-m3` (int8, unlike rows below 0.5). So does
  every question routed to the agent that the fast path answers instead: a fallback, or
  the agent switched off or warming up. The first draft gave those to lupe, and
  on dev two such answers became wrong (group F 35 of 40 instead of 37).
- **This mix was chosen after the test results were seen.** It is not the outcome of the
  pre-registered rule, which says bge everywhere, and no test run may be quoted for it.

## Alternatives Considered

1. bge everywhere, as the rule says: no gain in speed.
2. A small model everywhere: needs more group F evidence first.
3. Our distilled model on the fast path: ranks better than lupe on dev, with no gain in
   answers seen; a tie goes to the ready-made model by the M10 rule.

## Consequences

Positive:

- About 1.2 to 1.5 s less per fast-path answer. Inferred, not measured on Azure: lupe
  takes 0.31 of bge's time on a Windows laptop and 0.42 to 0.43 in the shipped Linux
  image on two cores (6 questions, two runs).
- On test, lupe's fast path gave bge's verdict on all 63 fines of groups A and B and
  refused all 11 of group E.

Tradeoffs:

- A second model in memory and in the image (142 MB, plus a 34 MB tokenizer). The
  shipped image peaks at 2.7 GB of the 4 GB, pipeline and agent context loaded, no asks.
- On test lupe missed the citation of one rule question that bge found (D009) and found
  one that bge missed (B057).
- Two score scales: each threshold belongs to one model.

## Follow-Up

- Read the rerank time and the memory on Azure after the deploy.
- More group F questions before one small model serves everything.
