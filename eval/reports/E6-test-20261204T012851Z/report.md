# Eval report E6-test-20261204T012851Z

- config: E6
- split: test
- commit: e0ba65d5b9ce4517d43ae066ea05a5a0e438fedf
- dirty: False
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024
- usage: {'calls': 62, 'prompt_tokens': 138646, 'completion_tokens': 5247}
- prompt_version: answer-v1
- dataset: eval/data/luatgt-temporalqa-v1.jsonl
- dataset_sha256: 1660d74b20c0a7b8cb755b60d6902a0922bf3502bbbec800fd3fd1943ce2b4d5
- corpus: data/processed/consolidated
- corpus_sha256: da159278392cc57914a50a5d4398bf325c12c8786617abb4f26eca6f8aa9712d
- samples: 62
- current: 2026-12-02
- k_context: 5
- k_retrieve: 10
- k_candidates: 30
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-04T01:28:51+00:00
- lookup: context
- refuse_below: None
- records_version: records-v1
- qu_prompt_version: qu-v1
- violations: data/processed/violations.jsonl
- violations_sha256: 6e02828db837d6468b9e928421dade117fbc47cc1c2b465efa96a1e782d74b89

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 1.00 [1.00, 1.00] n=20 | 0.74 [0.60, 0.88] n=20 | 0.95 [0.85, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 0.95 [0.85, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 0.92 [0.79, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | - | - | - |
| B | 1.00 [1.00, 1.00] n=17 | 0.85 [0.71, 0.97] n=17 | 0.94 [0.82, 1.00] n=17 | 1.00 [1.00, 1.00] n=17 | 1.00 [1.00, 1.00] n=17 | 1.00 [1.00, 1.00] n=17 | 0.87 [0.75, 0.97] n=17 | 1.00 [1.00, 1.00] n=17 | - | - | - |
| C | 0.67 [0.33, 0.89] n=9 | 0.94 [0.83, 1.00] n=9 | 0.83 [0.67, 0.94] n=9 | 0.89 [0.67, 1.00] n=9 | 0.83 [0.67, 0.94] n=9 | 1.00 [1.00, 1.00] n=9 | 0.94 [0.83, 1.00] n=9 | 0.32 [0.22, 0.42] n=9 | - | - | - |
| D | - | 0.75 [0.50, 0.95] n=10 | 0.80 [0.60, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 0.95 [0.85, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=6 | - | - | - | 1.00 [1.00, 1.00] n=6 | - | - | - |
| colloquial | 0.80 [0.50, 1.00] n=10 | 0.77 [0.58, 0.96] n=13 | 0.77 [0.54, 0.96] n=13 | 0.92 [0.77, 1.00] n=13 | 0.92 [0.81, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 0.74 [0.58, 0.90] n=13 | 0.82 [0.64, 1.00] n=13 | - | - | - |
| all | 0.93 [0.85, 1.00] n=46 | 0.81 [0.72, 0.89] n=56 | 0.90 [0.82, 0.96] n=56 | 0.98 [0.95, 1.00] n=62 | 0.96 [0.90, 0.99] n=56 | 1.00 [1.00, 1.00] n=56 | 0.91 [0.85, 0.97] n=56 | 0.90 [0.84, 0.96] n=62 | 0.86 [0.50, 1.00] n=62 | 1.00 [1.00, 1.00] n=62 | n=0 |
