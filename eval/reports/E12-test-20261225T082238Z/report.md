# Eval report E12-test-20261225T082238Z

- config: E12
- split: test
- commit: 6c1a1202ed1283bc6f2260bcabde300b88926c3e
- dirty: False
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048#onnx-int8
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024#onnx-int8
- usage: {'calls': 319, 'prompt_tokens': 454670, 'completion_tokens': 37175}
- prompt_version: answer-v2
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- corpus: data/processed/consolidated
- corpus_sha256: 48d1939758bba27d6be37c1f826a08011d8ca6cf14ba159297263ef6b0a2d905
- samples: 145
- ids: None
- current: 2026-12-23
- k_context: 5
- k_retrieve: 10
- k_candidates: 30
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-25T08:22:38+00:00
- lookup: context
- refuse_below: 0.5
- retrieve_with: both
- rerank_with: rewritten
- rerank_pool: 10
- records_version: records-v1
- qu_prompt_version: qu-v2
- violations: data/processed/violations.jsonl
- violations_sha256: 37ea31954887bf189ecb0a8e37ef199ba957a02fb612d81bfa59d5165025d94e

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.97 [0.91, 1.00] n=35 | 0.74 [0.63, 0.83] n=35 | 0.94 [0.86, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.90 [0.80, 0.97] n=35 | 1.00 [1.00, 1.00] n=35 | - | - | - | - |
| B | 1.00 [1.00, 1.00] n=28 | 0.83 [0.71, 0.94] n=28 | 0.93 [0.82, 1.00] n=28 | 1.00 [1.00, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 0.92 [0.82, 1.00] n=28 | 1.00 [1.00, 1.00] n=28 | - | - | - | - |
| C | 0.92 [0.77, 1.00] n=13 | 0.83 [0.70, 0.94] n=13 | 0.96 [0.88, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 0.96 [0.88, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 0.92 [0.81, 1.00] n=13 | 0.35 [0.26, 0.44] n=13 | - | - | - | - |
| D | - | 0.84 [0.68, 0.96] n=18 | 0.94 [0.83, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 0.97 [0.92, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | - | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=11 | - | - | - | 1.00 [1.00, 1.00] n=4 | - | - | - | - |
| F | - | - | - | 0.72 [0.57, 0.85] n=40 | 0.77 [0.68, 0.85] n=40 | 0.87 [0.80, 0.93] n=40 | 0.93 [0.86, 0.99] n=40 | 1.00 [1.00, 1.00] n=40 | 0.07 [0.00, 0.17] n=40 | - | - | - |
| colloquial | 0.95 [0.85, 1.00] n=20 | 0.82 [0.70, 0.91] n=23 | 0.98 [0.93, 1.00] n=23 | 0.82 [0.70, 0.91] n=44 | 0.88 [0.82, 0.94] n=44 | 0.93 [0.87, 0.97] n=44 | 0.94 [0.88, 0.99] n=44 | 0.95 [0.88, 1.00] n=44 | 0.14 [0.00, 0.29] n=21 | - | - | - |
| all | 0.97 [0.93, 1.00] n=76 | 0.80 [0.73, 0.86] n=94 | 0.94 [0.89, 0.98] n=94 | 0.92 [0.88, 0.97] n=145 | 0.90 [0.87, 0.94] n=134 | 0.94 [0.91, 0.97] n=134 | 0.92 [0.89, 0.96] n=134 | 0.94 [0.90, 0.97] n=138 | 0.07 [0.00, 0.17] n=40 | 0.50 [0.29, 0.71] n=145 | 1.00 [1.00, 1.00] n=145 | n=0 |
