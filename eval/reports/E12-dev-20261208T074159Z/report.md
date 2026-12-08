# Eval report E12-dev-20261208T074159Z

- config: E12
- split: dev
- commit: 70d3cfff0ecee2f7101f506255dcfb125c498292
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048#onnx-int8
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024#onnx-int8
- usage: {'calls': 59, 'prompt_tokens': 123800, 'completion_tokens': 4957}
- prompt_version: answer-v2
- dataset: eval/data/luatgt-temporalqa-v2.jsonl
- dataset_sha256: bf3b373b03b86bf9960e5fc47079531f496fc2441084f59d05945e3a8fcef19b
- corpus: data/processed/consolidated
- corpus_sha256: da159278392cc57914a50a5d4398bf325c12c8786617abb4f26eca6f8aa9712d
- samples: 57
- current: 2026-12-02
- k_context: 5
- k_retrieve: 10
- k_candidates: 30
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-08T07:41:59+00:00
- lookup: context
- refuse_below: 0.5
- retrieve_with: both
- rerank_with: rewritten
- rerank_pool: 10
- records_version: records-v1
- qu_prompt_version: qu-v1
- violations: data/processed/violations.jsonl
- violations_sha256: 616a3d27e9e487842b439a231527f75be14e454d1ac1c7359e234989ec21fc75

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - |
| B | 1.00 [1.00, 1.00] n=57 | 0.82 [0.75, 0.89] n=57 | 1.00 [1.00, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 0.94 [0.90, 0.98] n=57 | 1.00 [1.00, 1.00] n=57 | - | - | - |
| C | - | - | - | - | - | - | - | - | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - |
| colloquial | 1.00 [1.00, 1.00] n=10 | 0.85 [0.70, 0.95] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 0.83 [0.67, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | - | - | - |
| all | 1.00 [1.00, 1.00] n=57 | 0.82 [0.75, 0.89] n=57 | 1.00 [1.00, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 0.94 [0.90, 0.98] n=57 | 1.00 [1.00, 1.00] n=57 | - n=57 | - n=57 | n=0 |
