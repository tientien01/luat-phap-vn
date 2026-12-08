# Eval report E11-test-20261208T020430Z

- config: E11
- split: test
- commit: 9496940d589ec5acf42d2dfac150942fa29deac1
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048#onnx-int8
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024#onnx-int8
- usage: {'calls': 204, 'prompt_tokens': 239250, 'completion_tokens': 16260}
- prompt_version: answer-v1
- dataset: eval/data/luatgt-temporalqa-v2.jsonl
- dataset_sha256: bf3b373b03b86bf9960e5fc47079531f496fc2441084f59d05945e3a8fcef19b
- corpus: data/processed/consolidated
- corpus_sha256: da159278392cc57914a50a5d4398bf325c12c8786617abb4f26eca6f8aa9712d
- samples: 105
- current: 2026-12-02
- k_context: 5
- k_retrieve: 10
- k_candidates: 30
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-08T02:04:30+00:00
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
| A | 0.94 [0.86, 1.00] n=35 | 0.76 [0.66, 0.87] n=34 | 0.91 [0.80, 1.00] n=35 | 0.97 [0.91, 1.00] n=35 | 0.91 [0.80, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.86 [0.75, 0.94] n=35 | 1.00 [1.00, 1.00] n=35 | - | - | - |
| B | 0.93 [0.82, 1.00] n=28 | 0.85 [0.73, 0.96] n=26 | 0.86 [0.71, 0.96] n=28 | 0.93 [0.82, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 0.93 [0.84, 1.00] n=28 | 1.00 [1.00, 1.00] n=28 | - | - | - |
| C | 0.92 [0.77, 1.00] n=13 | 0.85 [0.71, 0.98] n=13 | 0.96 [0.88, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 0.96 [0.88, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 0.92 [0.81, 1.00] n=13 | 0.38 [0.32, 0.46] n=13 | - | - | - |
| D | - | 0.86 [0.72, 0.97] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 0.94 [0.86, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=11 | - | - | - | 1.00 [1.00, 1.00] n=4 | - | - | - |
| colloquial | 0.90 [0.75, 1.00] n=20 | 0.88 [0.75, 0.95] n=22 | 0.93 [0.83, 1.00] n=23 | 0.96 [0.87, 1.00] n=23 | 0.98 [0.93, 1.00] n=23 | 1.00 [1.00, 1.00] n=23 | 0.98 [0.93, 1.00] n=23 | 0.91 [0.82, 1.00] n=23 | - | - | - |
| all | 0.93 [0.87, 0.99] n=76 | 0.82 [0.76, 0.88] n=91 | 0.92 [0.86, 0.97] n=94 | 0.97 [0.93, 1.00] n=105 | 0.95 [0.91, 0.99] n=94 | 0.97 [0.93, 1.00] n=94 | 0.91 [0.86, 0.95] n=94 | 0.92 [0.87, 0.96] n=98 | 0.79 [0.55, 1.00] n=105 | 1.00 [1.00, 1.00] n=105 | n=0 |
