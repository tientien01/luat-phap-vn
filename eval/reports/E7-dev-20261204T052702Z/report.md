# Eval report E7-dev-20261204T052702Z

- config: E7
- split: dev
- commit: 6cfa6715588e5fd053b0cc7780aa362477a1da8e
- dirty: False
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024
- usage: {'calls': 226, 'prompt_tokens': 276281, 'completion_tokens': 17550}
- prompt_version: answer-v1
- dataset: eval/data/luatgt-temporalqa-v1.jsonl
- dataset_sha256: 1660d74b20c0a7b8cb755b60d6902a0922bf3502bbbec800fd3fd1943ce2b4d5
- corpus: data/processed/consolidated
- corpus_sha256: da159278392cc57914a50a5d4398bf325c12c8786617abb4f26eca6f8aa9712d
- samples: 117
- current: 2026-12-02
- k_context: 5
- k_retrieve: 10
- k_candidates: 30
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-04T05:27:02+00:00
- lookup: context
- refuse_below: 0.5
- retrieve_with: None
- records_version: records-v1
- qu_prompt_version: qu-v1
- violations: data/processed/violations.jsonl
- violations_sha256: 616a3d27e9e487842b439a231527f75be14e454d1ac1c7359e234989ec21fc75

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 1.00 [1.00, 1.00] n=40 | 0.82 [0.75, 0.89] n=40 | 1.00 [1.00, 1.00] n=40 | 1.00 [1.00, 1.00] n=40 | 1.00 [1.00, 1.00] n=40 | 1.00 [1.00, 1.00] n=40 | 0.95 [0.88, 1.00] n=40 | 1.00 [1.00, 1.00] n=40 | - | - | - |
| B | 0.97 [0.90, 1.00] n=30 | 0.83 [0.74, 0.91] n=29 | 0.97 [0.90, 1.00] n=30 | 0.97 [0.90, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | 0.94 [0.87, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | - | - | - |
| C | 0.93 [0.80, 1.00] n=15 | 0.98 [0.93, 1.00] n=15 | 0.97 [0.90, 1.00] n=15 | 1.00 [1.00, 1.00] n=15 | 0.97 [0.90, 1.00] n=15 | 1.00 [1.00, 1.00] n=15 | 0.97 [0.90, 1.00] n=15 | 0.31 [0.24, 0.39] n=15 | - | - | - |
| D | - | 0.93 [0.82, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - | 1.00 [1.00, 1.00] n=5 | - | - | - |
| colloquial | 1.00 [1.00, 1.00] n=17 | 0.84 [0.73, 0.94] n=23 | 1.00 [1.00, 1.00] n=23 | 1.00 [1.00, 1.00] n=23 | 1.00 [1.00, 1.00] n=23 | 1.00 [1.00, 1.00] n=23 | 0.89 [0.79, 0.98] n=23 | 0.80 [0.66, 0.93] n=23 | - | - | - |
| all | 0.98 [0.94, 1.00] n=85 | 0.87 [0.82, 0.91] n=104 | 0.99 [0.96, 1.00] n=105 | 0.99 [0.97, 1.00] n=117 | 1.00 [0.98, 1.00] n=105 | 1.00 [1.00, 1.00] n=105 | 0.96 [0.93, 0.98] n=105 | 0.91 [0.86, 0.95] n=110 | 0.92 [0.74, 1.00] n=117 | 1.00 [1.00, 1.00] n=117 | n=0 |
