# Eval report E10-dev-20261207T154440Z

- config: E10
- split: dev
- commit: 1983e9970149122cf7c8b3bc495612251be2d26c
- dirty: False
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024
- usage: {'calls': 424, 'prompt_tokens': 511213, 'completion_tokens': 33213}
- prompt_version: answer-v1
- dataset: eval/data/luatgt-temporalqa-v2.jsonl
- dataset_sha256: bf3b373b03b86bf9960e5fc47079531f496fc2441084f59d05945e3a8fcef19b
- corpus: data/processed/consolidated
- corpus_sha256: da159278392cc57914a50a5d4398bf325c12c8786617abb4f26eca6f8aa9712d
- samples: 211
- current: 2026-12-02
- k_context: 5
- k_retrieve: 10
- k_candidates: 30
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-07T15:44:40+00:00
- lookup: context
- refuse_below: None
- retrieve_with: both
- rerank_with: rewritten
- records_version: records-v1
- qu_prompt_version: qu-v1
- violations: data/processed/violations.jsonl
- violations_sha256: 616a3d27e9e487842b439a231527f75be14e454d1ac1c7359e234989ec21fc75

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.99 [0.96, 1.00] n=71 | 0.79 [0.73, 0.84] n=71 | 1.00 [1.00, 1.00] n=71 | 1.00 [1.00, 1.00] n=71 | 1.00 [1.00, 1.00] n=71 | 1.00 [1.00, 1.00] n=71 | 0.97 [0.93, 0.99] n=71 | 1.00 [1.00, 1.00] n=71 | - | - | - |
| B | 0.95 [0.88, 1.00] n=57 | 0.82 [0.75, 0.88] n=54 | 0.95 [0.88, 1.00] n=57 | 0.95 [0.88, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 0.95 [0.90, 0.98] n=57 | 1.00 [1.00, 1.00] n=57 | - | - | - |
| C | 0.48 [0.30, 0.67] n=27 | 0.90 [0.81, 0.98] n=27 | 0.74 [0.65, 0.83] n=27 | 0.81 [0.67, 0.96] n=27 | 0.74 [0.65, 0.83] n=27 | 0.76 [0.67, 0.85] n=27 | 0.96 [0.91, 1.00] n=27 | 0.60 [0.45, 0.74] n=27 | - | - | - |
| D | - | 0.89 [0.80, 0.96] n=35 | 0.97 [0.91, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | 0.99 [0.96, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | - | - | - |
| E | - | - | - | 0.95 [0.86, 1.00] n=21 | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - |
| colloquial | 0.93 [0.83, 1.00] n=30 | 0.85 [0.76, 0.93] n=34 | 0.94 [0.86, 1.00] n=36 | 0.93 [0.86, 1.00] n=43 | 1.00 [1.00, 1.00] n=36 | 1.00 [1.00, 1.00] n=36 | 0.91 [0.85, 0.97] n=36 | 0.90 [0.82, 0.97] n=43 | - | - | - |
| all | 0.88 [0.83, 0.94] n=155 | 0.83 [0.80, 0.87] n=187 | 0.94 [0.92, 0.97] n=190 | 0.96 [0.93, 0.99] n=211 | 0.96 [0.94, 0.98] n=190 | 0.97 [0.95, 0.98] n=190 | 0.96 [0.94, 0.98] n=190 | 0.95 [0.92, 0.97] n=202 | 0.71 [0.54, 0.88] n=211 | 0.95 [0.84, 1.00] n=211 | n=0 |
