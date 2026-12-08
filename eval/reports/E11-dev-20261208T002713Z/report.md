# Eval report E11-dev-20261208T002713Z

- config: E11
- split: dev
- commit: 8748c933002b5cd187992ccf43d855332428fc6e
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048#onnx-int8
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024#onnx-int8
- usage: {'calls': 419, 'prompt_tokens': 505683, 'completion_tokens': 33140}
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
- created_at: 2026-12-08T00:27:13+00:00
- lookup: context
- refuse_below: 0.5
- retrieve_with: both
- rerank_with: rewritten
- records_version: records-v1
- qu_prompt_version: qu-v1
- violations: data/processed/violations.jsonl
- violations_sha256: 616a3d27e9e487842b439a231527f75be14e454d1ac1c7359e234989ec21fc75
- rescored: {'commit': '16b652cf479642c212a14f82f5d631aced497cc9', 'dirty': True, 'at': '2026-12-08T01:15:22+00:00'}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.96 [0.90, 1.00] n=71 | 0.80 [0.73, 0.86] n=71 | 0.97 [0.93, 1.00] n=71 | 1.00 [1.00, 1.00] n=71 | 0.99 [0.96, 1.00] n=71 | 1.00 [1.00, 1.00] n=71 | 0.95 [0.91, 0.99] n=71 | 1.00 [1.00, 1.00] n=71 | - | - | - |
| B | 0.96 [0.91, 1.00] n=57 | 0.79 [0.72, 0.86] n=56 | 0.96 [0.91, 1.00] n=57 | 0.98 [0.95, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 0.94 [0.89, 0.97] n=57 | 1.00 [1.00, 1.00] n=57 | - | - | - |
| C | 0.93 [0.81, 1.00] n=27 | 0.83 [0.72, 0.92] n=27 | 0.98 [0.94, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 0.98 [0.94, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 0.87 [0.80, 0.94] n=27 | 0.30 [0.26, 0.34] n=27 | - | - | - |
| D | - | 0.92 [0.83, 0.98] n=35 | 0.97 [0.91, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | 0.99 [0.96, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=21 | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - |
| colloquial | 0.97 [0.90, 1.00] n=30 | 0.82 [0.74, 0.90] n=35 | 0.97 [0.92, 1.00] n=36 | 0.98 [0.93, 1.00] n=43 | 1.00 [1.00, 1.00] n=36 | 1.00 [1.00, 1.00] n=36 | 0.87 [0.79, 0.95] n=36 | 0.90 [0.82, 0.97] n=43 | - | - | - |
| all | 0.95 [0.92, 0.98] n=155 | 0.82 [0.78, 0.86] n=189 | 0.97 [0.94, 0.99] n=190 | 1.00 [0.99, 1.00] n=211 | 0.99 [0.98, 1.00] n=190 | 1.00 [1.00, 1.00] n=190 | 0.94 [0.92, 0.97] n=190 | 0.91 [0.87, 0.94] n=202 | 0.95 [0.85, 1.00] n=211 | 1.00 [1.00, 1.00] n=211 | n=0 |
