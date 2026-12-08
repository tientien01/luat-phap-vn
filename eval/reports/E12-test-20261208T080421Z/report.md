# Eval report E12-test-20261208T080421Z

- config: E12
- split: test
- commit: 955b6e749c88913ee36739c914c793fbc03c75ed
- dirty: False
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048#onnx-int8
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024#onnx-int8
- usage: {'calls': 125, 'prompt_tokens': 149355, 'completion_tokens': 10082}
- prompt_version: answer-v2
- dataset: eval/data/luatgt-temporalqa-v1.jsonl
- dataset_sha256: 1660d74b20c0a7b8cb755b60d6902a0922bf3502bbbec800fd3fd1943ce2b4d5
- corpus: data/processed/consolidated
- corpus_sha256: da159278392cc57914a50a5d4398bf325c12c8786617abb4f26eca6f8aa9712d
- samples: 62
- ids: None
- current: 2026-12-02
- k_context: 5
- k_retrieve: 10
- k_candidates: 30
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-08T08:04:21+00:00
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
| A | 0.95 [0.85, 1.00] n=20 | 0.69 [0.54, 0.82] n=20 | 0.90 [0.75, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 0.90 [0.75, 1.00] n=20 | 0.90 [0.75, 1.00] n=20 | 0.90 [0.75, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | - | - | - |
| B | 1.00 [1.00, 1.00] n=17 | 0.79 [0.65, 0.91] n=17 | 0.94 [0.82, 1.00] n=17 | 1.00 [1.00, 1.00] n=17 | 0.94 [0.82, 1.00] n=17 | 0.94 [0.82, 1.00] n=17 | 0.88 [0.74, 1.00] n=17 | 1.00 [1.00, 1.00] n=17 | - | - | - |
| C | 0.89 [0.67, 1.00] n=9 | 1.00 [1.00, 1.00] n=9 | 0.94 [0.83, 1.00] n=9 | 1.00 [1.00, 1.00] n=9 | 0.94 [0.83, 1.00] n=9 | 1.00 [1.00, 1.00] n=9 | 0.94 [0.83, 1.00] n=9 | 0.39 [0.28, 0.50] n=9 | - | - | - |
| D | - | 0.85 [0.65, 1.00] n=10 | 0.90 [0.70, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 0.90 [0.75, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=6 | - | - | - | 1.00 [1.00, 1.00] n=4 | - | - | - |
| colloquial | 0.90 [0.70, 1.00] n=10 | 0.81 [0.69, 0.92] n=13 | 0.96 [0.88, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 0.96 [0.88, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 0.96 [0.88, 1.00] n=13 | 0.82 [0.63, 1.00] n=13 | - | - | - |
| all | 0.96 [0.89, 1.00] n=46 | 0.80 [0.71, 0.88] n=56 | 0.92 [0.84, 0.98] n=56 | 1.00 [1.00, 1.00] n=62 | 0.94 [0.87, 0.99] n=56 | 0.95 [0.88, 1.00] n=56 | 0.90 [0.83, 0.96] n=56 | 0.91 [0.85, 0.96] n=60 | 1.00 [1.00, 1.00] n=62 | 1.00 [1.00, 1.00] n=62 | n=0 |
