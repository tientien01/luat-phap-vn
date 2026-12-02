# LuatGT-RAG

Temporal-aware retrieval-augmented question answering over Vietnamese road
traffic law: answers depend on the date a violation happened, not only on the
rules in force today. Product spec: [SPEC.md](SPEC.md).

## Results

Benchmark `LuatGT-TemporalQA` v1 (`eval/data/luatgt-temporalqa-v1.jsonl`):
179 human-reviewed questions (A current fines 60, B point-in-time 47,
C cross-period 24, D rules 30, E traps 18; 36 colloquial), split dev 117 /
test 62 by provision family. Pinned "today": 2026-12-02.

Test split, one run per configuration (SPEC §11.4). Cells: point estimate
[95% bootstrap CI, 1,000 resamples]; n per cell in the run's `report.md`.
Answer model: Azure OpenAI `gpt-4.1` (deployment `answer-main`), temperature 0.

| Config | Fine accuracy | Citation P | Citation R | Recall@10 | Temporal precision | Refusal P / R |
|---|---|---|---|---|---|---|
| B0 closed-book | 0.22 [0.11, 0.33] | 0.02 [0.00, 0.05] | 0.02 [0.00, 0.05] | – | – | 0.86 / 1.00 |
| B1 naive RAG | 0.41 [0.26, 0.54] | 0.23 [0.12, 0.35] | 0.23 [0.13, 0.34] | 0.65 [0.53, 0.77] | 0.45 [0.40, 0.51] | 0.83 / 0.83 |

Fine accuracy by group (test):

| Config | A current | B point-in-time | C cross-period | Colloquial |
|---|---|---|---|---|
| B0 | 0.25 [0.10, 0.45] n=20 | 0.24 [0.06, 0.47] n=17 | 0.11 [0.00, 0.33] n=9 | 0.20 [0.00, 0.50] n=10 |
| B1 | 0.60 [0.35, 0.80] n=20 | 0.29 [0.12, 0.53] n=17 | 0.22 [0.00, 0.44] n=9 | 0.40 [0.10, 0.70] n=10 |

Runs: `eval/reports/B0-test-20261202T172233Z/`,
`eval/reports/B1-test-20261202T172533Z/` (config, commit, dataset and corpus
hashes, token usage, per-sample answers). Dev runs are stored next to them.

What the numbers say, and what they do not:

- Retrieval helps current-law questions (A: 0.25 → 0.60) but barely moves
  point-in-time ones (B: 0.24 → 0.29): B1 retrieves chunks from the wrong
  period (temporal precision 0.25 on B). This is the direction SPEC §11.3
  predicts; with n = 17 the intervals overlap, so it is not yet shown.
- B1 cuts the law into fixed 512-token chunks, so a point is often separated
  from its clause's "Phạt tiền từ …" line and the model guesses the amount.
- Limits of v1: C gold spans two adjacent periods only; D has no
  point-deduction or rule-plus-penalty questions yet; provisions touched by
  238/2026 and 118/2025 are left out of gold; the corpus behind gold was
  measured at 98.0% precision (spot check, 95% CI 89.5–99.6%), so a few gold
  answers may be wrong.

Reproduce (needs Azure OpenAI variables, see `.env.example`):

```bash
uv sync --group embed
uv run python eval/validate_dataset.py --current 2026-12-02 eval/data/luatgt-temporalqa-v1.jsonl
uv run --env-file .env python eval/run_eval.py --config B0 --split dev
uv run --env-file .env python eval/run_eval.py --config B1 --split dev
```
