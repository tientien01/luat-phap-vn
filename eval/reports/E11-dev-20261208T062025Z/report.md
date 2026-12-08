# Eval report E11-dev-20261208T062025Z

- config: E11
- split: dev
- commit: 5a1429a59a7a170b32ff75046c3d92165aaf8445
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048#onnx-int8
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024#onnx-int8
- usage: {'calls': 420, 'prompt_tokens': 510886, 'completion_tokens': 33369}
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
- created_at: 2026-12-08T06:20:25+00:00
- lookup: context
- refuse_below: 0.5
- retrieve_with: both
- rerank_with: rewritten
- rerank_pool: None
- records_version: records-v1
- qu_prompt_version: qu-v1
- violations: data/processed/violations.jsonl
- violations_sha256: 616a3d27e9e487842b439a231527f75be14e454d1ac1c7359e234989ec21fc75

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 1.00 [1.00, 1.00] n=71 | 0.80 [0.74, 0.86] n=71 | 1.00 [1.00, 1.00] n=71 | 1.00 [1.00, 1.00] n=71 | 1.00 [1.00, 1.00] n=71 | 1.00 [1.00, 1.00] n=71 | 0.95 [0.90, 0.98] n=71 | 1.00 [1.00, 1.00] n=71 | - | - | - |
| B | 0.95 [0.88, 1.00] n=57 | 0.80 [0.73, 0.87] n=55 | 0.95 [0.88, 1.00] n=57 | 0.96 [0.91, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 0.94 [0.90, 0.98] n=57 | 1.00 [1.00, 1.00] n=57 | - | - | - |
| C | 0.93 [0.81, 1.00] n=27 | 0.84 [0.74, 0.93] n=27 | 0.98 [0.94, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 0.98 [0.94, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 0.85 [0.78, 0.94] n=27 | 0.31 [0.26, 0.35] n=27 | - | - | - |
| D | - | 0.93 [0.85, 1.00] n=35 | 0.97 [0.91, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | 0.99 [0.96, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=21 | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - |
| colloquial | 0.93 [0.83, 1.00] n=30 | 0.84 [0.75, 0.92] n=34 | 0.94 [0.86, 1.00] n=36 | 0.95 [0.88, 1.00] n=43 | 1.00 [1.00, 1.00] n=36 | 1.00 [1.00, 1.00] n=36 | 0.87 [0.78, 0.94] n=36 | 0.90 [0.82, 0.97] n=43 | - | - | - |
| all | 0.97 [0.94, 0.99] n=155 | 0.83 [0.79, 0.87] n=188 | 0.98 [0.95, 0.99] n=190 | 0.99 [0.98, 1.00] n=211 | 1.00 [0.99, 1.00] n=190 | 1.00 [1.00, 1.00] n=190 | 0.94 [0.91, 0.96] n=190 | 0.91 [0.87, 0.94] n=202 | 0.91 [0.78, 1.00] n=211 | 1.00 [1.00, 1.00] n=211 | n=0 |
