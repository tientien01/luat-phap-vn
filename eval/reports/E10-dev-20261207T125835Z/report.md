# Eval report E10-dev-20261207T125835Z

- config: E10
- split: dev
- commit: 4a5b3508ed85dbb6d8cac3d66d7bfe1abe165219
- dirty: False
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048#onnx-int8
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024#onnx-int8
- usage: {'calls': 230, 'prompt_tokens': 273730, 'completion_tokens': 17608}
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
- created_at: 2026-12-07T12:58:35+00:00
- lookup: context
- refuse_below: 0.5
- retrieve_with: both
- rerank_with: rewritten
- records_version: records-v1
- qu_prompt_version: qu-v1
- violations: data/processed/violations.jsonl
- violations_sha256: 616a3d27e9e487842b439a231527f75be14e454d1ac1c7359e234989ec21fc75

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 1.00 [1.00, 1.00] n=40 | 0.83 [0.75, 0.90] n=40 | 1.00 [1.00, 1.00] n=40 | 1.00 [1.00, 1.00] n=40 | 1.00 [1.00, 1.00] n=40 | 1.00 [1.00, 1.00] n=40 | 0.97 [0.93, 1.00] n=40 | 1.00 [1.00, 1.00] n=40 | - | - | - |
| B | 0.97 [0.90, 1.00] n=30 | 0.82 [0.72, 0.92] n=30 | 0.97 [0.90, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | 0.95 [0.90, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | - | - | - |
| C | 0.93 [0.80, 1.00] n=15 | 0.98 [0.93, 1.00] n=15 | 0.97 [0.90, 1.00] n=15 | 1.00 [1.00, 1.00] n=15 | 0.97 [0.90, 1.00] n=15 | 1.00 [1.00, 1.00] n=15 | 0.97 [0.90, 1.00] n=15 | 0.29 [0.21, 0.35] n=15 | - | - | - |
| D | - | 0.96 [0.88, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - | 1.00 [1.00, 1.00] n=5 | - | - | - |
| colloquial | 1.00 [1.00, 1.00] n=17 | 0.87 [0.77, 0.96] n=23 | 1.00 [1.00, 1.00] n=23 | 1.00 [1.00, 1.00] n=23 | 1.00 [1.00, 1.00] n=23 | 1.00 [1.00, 1.00] n=23 | 0.91 [0.82, 0.98] n=23 | 0.82 [0.69, 0.93] n=23 | - | - | - |
| all | 0.98 [0.94, 1.00] n=85 | 0.87 [0.83, 0.91] n=105 | 0.99 [0.96, 1.00] n=105 | 1.00 [1.00, 1.00] n=117 | 1.00 [0.98, 1.00] n=105 | 1.00 [1.00, 1.00] n=105 | 0.97 [0.94, 0.99] n=105 | 0.90 [0.85, 0.94] n=110 | 1.00 [1.00, 1.00] n=117 | 1.00 [1.00, 1.00] n=117 | n=0 |
