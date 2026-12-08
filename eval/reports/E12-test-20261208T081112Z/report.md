# Eval report E12-test-20261208T081112Z

- config: E12
- split: test
- commit: 2850646dd1e9e4364d81bb827b81b01846d5cf13
- dirty: False
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048#onnx-int8
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024#onnx-int8
- usage: {'calls': 206, 'prompt_tokens': 244464, 'completion_tokens': 16756}
- prompt_version: answer-v2
- dataset: eval/data/luatgt-temporalqa-v2.jsonl
- dataset_sha256: bf3b373b03b86bf9960e5fc47079531f496fc2441084f59d05945e3a8fcef19b
- corpus: data/processed/consolidated
- corpus_sha256: da159278392cc57914a50a5d4398bf325c12c8786617abb4f26eca6f8aa9712d
- samples: 105
- ids: None
- current: 2026-12-02
- k_context: 5
- k_retrieve: 10
- k_candidates: 30
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-08T08:11:12+00:00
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
| A | 0.94 [0.86, 1.00] n=35 | 0.76 [0.65, 0.85] n=34 | 0.91 [0.80, 1.00] n=35 | 0.97 [0.91, 1.00] n=35 | 0.91 [0.80, 1.00] n=35 | 0.91 [0.80, 1.00] n=35 | 0.89 [0.77, 0.97] n=35 | 1.00 [1.00, 1.00] n=35 | - | - | - |
| B | 1.00 [1.00, 1.00] n=28 | 0.82 [0.69, 0.93] n=28 | 0.93 [0.82, 1.00] n=28 | 1.00 [1.00, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 0.93 [0.84, 1.00] n=28 | 1.00 [1.00, 1.00] n=28 | - | - | - |
| C | 0.92 [0.77, 1.00] n=13 | 0.87 [0.74, 0.98] n=13 | 0.96 [0.88, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 0.96 [0.88, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 0.34 [0.25, 0.44] n=13 | - | - | - |
| D | - | 0.84 [0.68, 0.96] n=18 | 0.94 [0.83, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 0.97 [0.92, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=11 | - | - | - | 1.00 [1.00, 1.00] n=4 | - | - | - |
| colloquial | 0.95 [0.85, 1.00] n=20 | 0.84 [0.74, 0.93] n=23 | 0.98 [0.93, 1.00] n=23 | 1.00 [1.00, 1.00] n=23 | 0.98 [0.93, 1.00] n=23 | 1.00 [1.00, 1.00] n=23 | 0.96 [0.89, 1.00] n=23 | 0.90 [0.78, 1.00] n=23 | - | - | - |
| all | 0.96 [0.92, 1.00] n=76 | 0.81 [0.74, 0.86] n=93 | 0.93 [0.88, 0.98] n=94 | 0.99 [0.97, 1.00] n=105 | 0.95 [0.91, 0.99] n=94 | 0.96 [0.91, 0.99] n=94 | 0.93 [0.88, 0.97] n=94 | 0.91 [0.86, 0.95] n=98 | 0.92 [0.71, 1.00] n=105 | 1.00 [1.00, 1.00] n=105 | n=0 |
