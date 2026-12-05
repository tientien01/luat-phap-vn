# Eval report E9-test-20261204T183355Z

- config: E9
- split: test
- commit: 9ecd2d0290acfb395d5c3455c2ec5ebf164ad537
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048#onnx-int8
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024#onnx-int8
- usage: {'calls': 121, 'prompt_tokens': 141065, 'completion_tokens': 9420}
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
- created_at: 2026-12-04T18:33:55+00:00
- lookup: context
- refuse_below: 0.5
- retrieve_with: both
- records_version: records-v1
- qu_prompt_version: qu-v1
- violations: data/processed/violations.jsonl
- violations_sha256: 616a3d27e9e487842b439a231527f75be14e454d1ac1c7359e234989ec21fc75

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.90 [0.75, 1.00] n=20 | 0.72 [0.57, 0.85] n=20 | 0.90 [0.75, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 0.90 [0.75, 1.00] n=20 | 0.95 [0.85, 1.00] n=20 | 0.91 [0.76, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | - | - | - |
| B | 0.94 [0.82, 1.00] n=17 | 0.84 [0.69, 0.97] n=16 | 0.88 [0.71, 1.00] n=17 | 0.94 [0.82, 1.00] n=17 | 0.94 [0.82, 1.00] n=17 | 0.94 [0.82, 1.00] n=17 | 0.88 [0.74, 1.00] n=17 | 1.00 [1.00, 1.00] n=17 | - | - | - |
| C | 0.89 [0.67, 1.00] n=9 | 0.91 [0.78, 1.00] n=9 | 0.94 [0.83, 1.00] n=9 | 1.00 [1.00, 1.00] n=9 | 0.94 [0.83, 1.00] n=9 | 1.00 [1.00, 1.00] n=9 | 1.00 [1.00, 1.00] n=9 | 0.37 [0.29, 0.44] n=9 | - | - | - |
| D | - | 0.80 [0.60, 0.95] n=10 | 0.90 [0.70, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 0.95 [0.85, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=6 | - | - | - | 1.00 [1.00, 1.00] n=4 | - | - | - |
| colloquial | 0.90 [0.70, 1.00] n=10 | 0.85 [0.73, 0.96] n=13 | 0.96 [0.88, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 0.96 [0.88, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 0.92 [0.81, 1.00] n=13 | 0.82 [0.65, 1.00] n=13 | - | - | - |
| all | 0.91 [0.83, 0.98] n=46 | 0.80 [0.72, 0.88] n=55 | 0.90 [0.81, 0.96] n=56 | 0.98 [0.95, 1.00] n=62 | 0.94 [0.87, 0.99] n=56 | 0.96 [0.91, 1.00] n=56 | 0.92 [0.85, 0.98] n=56 | 0.91 [0.85, 0.96] n=60 | 0.86 [0.50, 1.00] n=62 | 1.00 [1.00, 1.00] n=62 | n=0 |
