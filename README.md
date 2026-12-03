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
| B0 closed-book | 0.20 [0.09, 0.30] | 0.02 [0.00, 0.05] | 0.02 [0.00, 0.05] | – | – | 0.86 [0.50, 1.00] / 1.00 [1.00, 1.00] |
| B1 naive RAG | 0.37 [0.24, 0.52] | 0.22 [0.12, 0.33] | 0.23 [0.13, 0.34] | 0.65 [0.53, 0.77] | 0.45 [0.40, 0.51] | 0.83 [0.50, 1.00] / 0.83 [0.43, 1.00] |

Fine accuracy by group (test). A C answer counts only when it states each
change date and each period's amounts in order:

| Config | A current | B point-in-time | C cross-period | Colloquial |
|---|---|---|---|---|
| B0 | 0.25 [0.10, 0.45] n=20 | 0.24 [0.06, 0.47] n=17 | 0.00 [0.00, 0.00] n=9 | 0.10 [0.00, 0.30] n=10 |
| B1 | 0.60 [0.35, 0.80] n=20 | 0.29 [0.12, 0.53] n=17 | 0.00 [0.00, 0.00] n=9 | 0.30 [0.00, 0.60] n=10 |

Runs: `eval/reports/B0-test-20261202T172233Z/`,
`eval/reports/B1-test-20261202T172533Z/` (config, commit, dataset and corpus
hashes, token usage, per-sample answers). Dev runs are stored next to them.
Answer metrics were rescored from the stored answers with `eval/rescore.py`
(no new model calls); each `run.json` records the scorer commit under
`rescored`.

What the numbers say, and what they do not:

- Retrieval helps current-law questions (A: 0.25 → 0.60) but barely moves
  point-in-time ones (B: 0.24 → 0.29): B1 retrieves chunks from the wrong
  period (temporal precision 0.25 on B). This is the direction SPEC §11.3
  predicts; with n = 17 the intervals overlap, so it is not yet shown.
- B1 cuts the law into fixed 512-token chunks, so a point is often separated
  from its clause's "Phạt tiền từ …" line and the model guesses the amount.
- Neither baseline gets a cross-period question right (C: 0/9 each). The
  three test answers with the right amounts all name the wrong change date
  (01/01/2024 or 01/07/2024; it is 01/01/2025).
- Limits of v1: C gold spans two adjacent periods only; D has no
  point-deduction or rule-plus-penalty questions yet; provisions touched by
  238/2026 and 118/2025 are left out of gold; the corpus behind gold was
  measured at 98.0% precision (spot check, 95% CI 89.5–99.6%), so a few gold
  answers may be wrong. An article cited without a full document number
  ("Điều 7 Nghị định 168") counts as a wrong citation; one the parser
  cannot split out of a list is not counted. A C answer that adds an extra period
  with repeated amounts is not penalized.

Reproduce (needs Azure OpenAI variables, see `.env.example`). The corpus is
not in git: download each file listed in `data/sources.yaml` by hand into
`data/raw/`, then check and consolidate it into `data/processed/consolidated/`:

```bash
uv sync --group embed
uv run python -m luatgt.ingest.fetch        # every listed file exists, hash matches
uv run python -m luatgt.ingest.consolidate  # writes data/processed/consolidated/
uv run python eval/validate_dataset.py --current 2026-12-02 eval/data/luatgt-temporalqa-v1.jsonl
uv run --env-file .env python eval/run_eval.py --config B0 --split dev
uv run --env-file .env python eval/run_eval.py --config B1 --split dev
```
