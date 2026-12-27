# Eval report E12-dev-20261225T035753Z

- config: E12
- split: dev
- commit: 81e5424488ae6036d4e6a01e01e7c9bae16940e6
- dirty: False
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048#onnx-int8
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024#onnx-int8
- usage: {'calls': 406, 'prompt_tokens': 553695, 'completion_tokens': 35943}
- prompt_version: answer-v2
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- corpus: data/processed/consolidated
- corpus_sha256: 48d1939758bba27d6be37c1f826a08011d8ca6cf14ba159297263ef6b0a2d905
- samples: 251
- ids: None
- current: 2026-12-23
- k_context: 5
- k_retrieve: 10
- k_candidates: 30
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-25T03:57:53+00:00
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
| A | 0.99 [0.96, 1.00] n=71 | 0.77 [0.71, 0.84] n=71 | 0.99 [0.96, 1.00] n=71 | 1.00 [1.00, 1.00] n=71 | 0.99 [0.96, 1.00] n=71 | 0.99 [0.96, 1.00] n=71 | 0.96 [0.92, 0.99] n=71 | 1.00 [1.00, 1.00] n=71 | - | - | - | - |
| B | 0.96 [0.91, 1.00] n=57 | 0.75 [0.68, 0.83] n=57 | 0.96 [0.91, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 0.96 [0.93, 0.99] n=57 | 1.00 [1.00, 1.00] n=57 | - | - | - | - |
| C | 0.93 [0.81, 1.00] n=27 | 0.80 [0.70, 0.89] n=27 | 0.98 [0.94, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 0.98 [0.94, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 0.91 [0.83, 0.98] n=27 | 0.31 [0.27, 0.37] n=27 | - | - | - | - |
| D | - | 0.89 [0.78, 0.98] n=34 | 0.89 [0.77, 0.97] n=35 | 0.97 [0.91, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.91 [0.83, 0.99] n=35 | 1.00 [1.00, 1.00] n=34 | - | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=21 | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - | - |
| F | - | - | - | 0.70 [0.55, 0.82] n=40 | 0.81 [0.74, 0.87] n=40 | 0.88 [0.82, 0.93] n=40 | 0.91 [0.85, 0.96] n=40 | 1.00 [1.00, 1.00] n=40 | 0.15 [0.05, 0.28] n=40 | - | - | - |
| colloquial | 1.00 [1.00, 1.00] n=30 | 0.82 [0.75, 0.91] n=36 | 1.00 [1.00, 1.00] n=36 | 0.89 [0.81, 0.95] n=64 | 0.92 [0.88, 0.96] n=57 | 0.95 [0.92, 0.98] n=57 | 0.96 [0.92, 0.99] n=57 | 0.93 [0.88, 0.98] n=64 | 0.24 [0.05, 0.43] n=21 | - | - | - |
| all | 0.97 [0.94, 0.99] n=155 | 0.79 [0.75, 0.83] n=189 | 0.96 [0.93, 0.99] n=190 | 0.95 [0.92, 0.98] n=251 | 0.95 [0.93, 0.97] n=230 | 0.97 [0.95, 0.98] n=230 | 0.94 [0.92, 0.96] n=230 | 0.92 [0.89, 0.95] n=241 | 0.15 [0.05, 0.28] n=40 | 0.62 [0.46, 0.79] n=251 | 1.00 [1.00, 1.00] n=251 | n=0 |
